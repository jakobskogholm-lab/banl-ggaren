"""Analys av en bana sträcka för sträcka: bästa väg, vägvalsalternativ och regelkontroll."""
from __future__ import annotations

import math

import networkx as nx
import numpy as np
from scipy.ndimage import binary_dilation
from skimage.graph import MCP_Geometric

from .terrain import Terrain


def _route(pace, p, q):
    m = MCP_Geometric(pace)
    m.find_costs([p], [q])
    return np.array(m.traceback(q))


def _length(tr, res):
    return float(np.hypot(*np.diff(tr, axis=0).T).sum() * res) if len(tr) > 1 else 0.0


def analyse(t: Terrain, course, rules: dict) -> None:
    """Fyller course.legs med mått och vägval, och course.warnings med regelvarningar."""
    res = t.res
    vv = rules.get('vagval', {})
    slower = vv.get('alternativ_max_langsammare', 0.15)
    corr = max(1, int(vv.get('korridor_m', 40) / res))
    legs, warnings = [], []
    ctl = course.controls
    for i, (a, b) in enumerate(zip(ctl, ctl[1:])):
        pad = int(300 / res)
        r0, c0 = max(min(a.rc[0], b.rc[0]) - pad, 0), max(min(a.rc[1], b.rc[1]) - pad, 0)
        r1, c1 = min(max(a.rc[0], b.rc[0]) + pad, t.shape[0]), min(max(a.rc[1], b.rc[1]) + pad, t.shape[1])
        pace = t.pace[r0:r1, c0:c1]
        p, q = (a.rc[0] - r0, a.rc[1] - c0), (b.rc[0] - r0, b.rc[1] - c0)
        r1_ = _route(pace, p, q)
        cost1 = float(sum(pace[y, x] for y, x in r1_) * res)
        band = np.zeros(pace.shape, bool); band[r1_[:, 0], r1_[:, 1]] = True
        band = binary_dilation(band, iterations=corr)
        e = int(30 / res)
        band[max(p[0] - e, 0):p[0] + e + 1, max(p[1] - e, 0):p[1] + e + 1] = False
        band[max(q[0] - e, 0):q[0] + e + 1, max(q[1] - e, 0):q[1] + e + 1] = False
        pc = pace.copy(); pc[band] *= 5
        r2_ = _route(pc, p, q)
        cost2 = float(sum(pace[y, x] for y, x in r2_) * res)
        choice = cost2 <= (1 + slower) * cost1
        leg = {
            'nr': i + 1,
            'namn': 'S–1' if i == 0 else (f'{i}–M' if i == len(ctl) - 2 else f'{i}–{i + 1}'),
            'till': b.desc,
            'fagelvag_m': round(math.dist(a.rc, b.rc) * res),
            'basta_vag_m': round(_length(r1_, res)),
            'vagval': choice,
            'alternativ_langsammare': round(cost2 / cost1 - 1, 2) if cost1 else None,
            'rutt': (r1_ + (r0, c0)).tolist(),
            'alt_rutt': (r2_ + (r0, c0)).tolist() if choice else None,
        }
        if a.node is not None and b.node is not None:
            try:
                path = nx.shortest_path(t.graph, a.node, b.node, weight='len')
                leg['valsituationer'] = sum(1 for n in path[1:-1] if t.graph.degree(n) >= 3)
            except nx.NetworkXNoPath:
                pass
        legs.append(leg)
    for i, (a, b, c) in enumerate(zip(ctl, ctl[1:], ctl[2:])):
        v1 = np.subtract(a.rc, b.rc); v2 = np.subtract(c.rc, b.rc)
        ang = math.degrees(math.acos(np.clip(v1 @ v2 / np.linalg.norm(v1) / np.linalg.norm(v2), -1, 1)))
        if ang < 45:
            warnings.append(f'Spetsig vinkel ({ang:.0f}°) vid kontroll {i + 1}: risk för hundben.')
    mids = ctl[1:-1]
    for i in range(len(mids)):
        for j in range(i + 2, len(mids)):
            d = math.dist(mids[i].rc, mids[j].rc) * res
            if d < 100:
                warnings.append(f'Kontroll {i + 1} och {j + 1} ligger bara {d:.0f} m isär: risk att löparen tar fel kontroll.')
    tot = sum(l['fagelvag_m'] for l in legs)
    bl = rules['banlangd_m']
    if not bl['min'] <= tot <= bl['max']:
        warnings.append(f'Banlängden {tot} m ligger utanför {bl["min"]:.0f}–{bl["max"]:.0f} m.')
    warnings.append('Kontrollplatserna är bara kontrollerade mot kartan, inte i terrängen.')
    course.legs, course.warnings = legs, warnings


def summary(course) -> str:
    tot = sum(l['fagelvag_m'] for l in course.legs)
    nv = sum(1 for l in course.legs if l['vagval'])
    nt = sum(1 for c in course.controls[1:-1] if not c.on_path)
    return (f'{tot / 1000:.1f} km'.replace('.', ',') + f' · {len(course.controls) - 2} kontroller · '
            f'{nv} vägvalssträckor · {nt} terrängkontroller')
