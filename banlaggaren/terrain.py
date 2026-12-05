"""Terrängmodell: löpbarhetsrutnät, hinder, stignät, uppfångare och kontrollkandidater.

Byggs en gång per karta och sparas (cache) så att banläggning går snabbt.
Rutnätets celler har storleken `res` meter. Cell (rad, kol) motsvarar
papperskoordinat x = X0 + (kol + 0.5) * U, y = Y1 - (rad + 0.5) * U, där U är
cellstorleken i 0,01 mm.
"""
from __future__ import annotations

import hashlib
import os
import pickle
from dataclasses import dataclass, field

import numpy as np
import sknw
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation, binary_erosion
from skimage.morphology import skeletonize

from . import symbols as S
from .ocad import OcadMap, load, rings

CACHE_VERSION = 1


@dataclass
class Terrain:
    map_path: str
    scale: float
    res: float
    X0: float
    Y1: float
    U: float
    layers: dict
    pace: np.ndarray
    catch: np.ndarray
    graph: object
    features: list = field(default_factory=list)   # [{'rc':(r,c),'desc':..,'kind':..}]

    @property
    def shape(self):
        return self.pace.shape

    # --- koordinater ---
    def mm_to_cell(self, x_mm, y_mm):
        x, y = x_mm * 100, y_mm * 100
        return int((self.Y1 - y) / self.U), int((x - self.X0) / self.U)

    def cell_to_mm(self, r, c):
        return round(float(self.X0 + (c + 0.5) * self.U) / 100, 2), round(float(self.Y1 - (r + 0.5) * self.U) / 100, 2)

    def snap(self, rc, radius=20):
        """Närmaste passerbara cell."""
        r, c = rc
        r0, c0 = max(r - radius, 0), max(c - radius, 0)
        win = np.isfinite(self.pace[r0:r + radius + 1, c0:c + radius + 1])
        ys, xs = np.where(win)
        if not len(ys):
            raise ValueError('Ingen passerbar mark nära punkten')
        k = np.argmin((ys + r0 - r) ** 2 + (xs + c0 - c) ** 2)
        return int(ys[k] + r0), int(xs[k] + c0)


def _extent(m: OcadMap):
    pts = np.array([(x, y) for o in m.objects if o.sym in S.EXTENT for x, y, _, _ in o.pts])
    if len(pts) < 10:
        pts = np.array([(x, y) for o in m.objects for x, y, _, _ in o.pts])
    lo = np.percentile(pts, 0.5, axis=0); hi = np.percentile(pts, 99.5, axis=0)
    pad = (hi - lo) * 0.03
    return lo[0] - pad[0], hi[0] + pad[0], lo[1] - pad[1], hi[1] + pad[1]


def build(m: OcadMap, res: float = 2.5, log=print) -> Terrain:
    X0, X1, Y0, Y1 = _extent(m)
    U = res / (m.scale * 1e-5)
    W = int((X1 - X0) / U) + 1
    H = int((Y1 - Y0) / U) + 1
    tf = lambda x, y: ((x - X0) / U, (Y1 - y) / U)
    log(f'Rutnät {W}×{H} celler à {res} m ({W * res / 1000:.1f} × {H * res / 1000:.1f} km)')

    def area(codes):
        img = np.zeros((H, W), bool)
        for o in m.objects:
            if o.sym not in codes or o.otp != 3:
                continue
            rs = [r for r in rings(o, tf) if len(r) >= 3]
            if not rs:
                continue
            xs = [p[0] for r in rs for p in r]; ys = [p[1] for r in rs for p in r]
            bx0, by0 = max(int(min(xs)) - 1, 0), max(int(min(ys)) - 1, 0)
            bx1, by1 = min(int(max(xs)) + 2, W), min(int(max(ys)) + 2, H)
            if bx1 <= bx0 or by1 <= by0:
                continue
            acc = np.zeros((by1 - by0, bx1 - bx0), bool)
            for r in rs:                       # XOR ger hål i ytor
                t = Image.new('1', (bx1 - bx0, by1 - by0), 0)
                ImageDraw.Draw(t).polygon([(x - bx0, y - by0) for x, y in r], fill=1)
                acc ^= np.array(t)
            img[by0:by1, bx0:bx1] |= acc
        return img

    def line(codes, width):
        im = Image.new('1', (W, H), 0); dr = ImageDraw.Draw(im)
        for o in m.objects:
            if o.sym in codes and o.otp in (2, 3):
                for r in rings(o, tf):
                    dr.line(r, fill=1, width=width)
        return np.array(im)

    L = {k: area(v) for k, v in S.AREAS.items()}
    L.update({k: line(c, w) for k, (c, w) in S.LINES.items()})

    pace = np.ones((H, W))
    for k, v in S.PACE:
        if k in ('pathfaint', 'path', 'road', 'roadbig', 'bridge'):
            continue
        pace[L[k]] = v
    blocked = np.zeros((H, W), bool)
    for k in S.BLOCKED:
        blocked |= L[k]
    pace[blocked] = np.inf
    for k, v in S.PACE:                         # stigar och broar sist: passerbara genom hinder
        if k in ('pathfaint', 'path', 'road', 'roadbig', 'bridge'):
            pace[L[k]] = v
    # uppfångare: linjer och kanter
    edge = lambda a: a & ~binary_erosion(a, iterations=1)
    catch = (L['path'] | L['road'] | L['roadbig'] | L['stream'] | L['fence'] | L['fence_ok'] | L['cliff']
             | edge(L['open'] | L['rough']) | edge(L['marsh'] | L['marsh_x']) | edge(L['water']))

    # stignät
    hand = L['path'] | L['road'] | L['roadbig']
    G = sknw.build_sknw(skeletonize(hand))
    near_road = binary_dilation(L['road'], iterations=3)
    near_big = binary_dilation(L['roadbig'], iterations=3)
    for n in G.nodes:
        r, c = map(int, G.nodes[n]['o'])
        deg = G.degree(n)
        G.nodes[n]['rc'] = (r, c)
        G.nodes[n]['bigroad'] = bool(near_big[r, c])
        G.nodes[n]['desc'] = ('Stigslut' if deg == 1 else 'Väg-/stigkorsning' if near_road[r, c]
                              else 'Stigkorsning' if deg >= 4 else 'Stigförgrening')
    for _, _, dd in G.edges(data=True):
        dd['len'] = dd['weight'] * res
    log(f'Stignät: {G.number_of_nodes()} noder, {G.number_of_edges()} sträckor')

    # punktföremål
    feats = []
    for o in m.objects:
        k = o.sym // 1000
        if o.sym % 1000 == 0 and k in S.FEATURES and o.pts:
            x, y = tf(*o.pts[0][:2])
            r, c = int(y), int(x)
            if 0 <= r < H and 0 <= c < W:
                feats.append({'rc': (r, c), 'kind': k, 'desc': S.FEATURES[k]})
    log(f'Punktföremål: {len(feats)}')

    return Terrain(map_path=m.path, scale=m.scale, res=res, X0=X0, Y1=Y1, U=U,
                   layers=L, pace=pace, catch=catch, graph=G, features=feats)


def load_terrain(path: str, res: float = 2.5, cache_dir: str = '.cache', log=print) -> Terrain:
    """Läs kartan och bygg terrängmodellen, eller hämta den från cache."""
    h = hashlib.sha1(open(path, 'rb').read()).hexdigest()[:12]
    os.makedirs(cache_dir, exist_ok=True)
    cpath = os.path.join(cache_dir, f'terrain_{h}_{res}_v{CACHE_VERSION}.pkl')
    if os.path.exists(cpath):
        t = pickle.load(open(cpath, 'rb'))
        t.map_path = path
        return t
    t = build(load(path), res=res, log=log)
    pickle.dump(t, open(cpath, 'wb'))
    return t
