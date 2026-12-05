"""Sökning efter banor som följer reglerna för en nivå, från vald start till valt mål."""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

import networkx as nx
import numpy as np
import warnings

from skimage.graph import MCP_Geometric

warnings.filterwarnings('ignore', message='.*max_cumulative_cost.*')

from .terrain import Terrain


@dataclass
class Control:
    rc: tuple            # cell (rad, kol) i hela kartan
    desc: str
    on_path: bool
    node: object = None  # nod i stignätet, om kontrollen ligger där


@dataclass
class Course:
    level: str
    controls: list       # [start, k1, ..., mål]
    score: float = 0.0
    legs: list = field(default_factory=list)   # fylls av analysis.analyse

    @property
    def length_m(self):
        return sum(l['fagelvag_m'] for l in self.legs) if self.legs else None


class Planner:
    def __init__(self, t: Terrain, rules: dict, start_mm, finish_mm, log=print):
        self.t, self.R, self.log = t, rules, log
        self.res = t.res
        start = t.snap(t.mm_to_cell(*start_mm))
        finish = t.snap(t.mm_to_cell(*finish_mm))
        maxlen = rules['banlangd_m']['max']
        rad = int((maxlen * 0.5 + 400) / self.res)
        mid = ((start[0] + finish[0]) // 2, (start[1] + finish[1]) // 2)
        H, W = t.shape
        self.r0, self.c0 = max(mid[0] - rad, 0), max(mid[1] - rad, 0)
        self.r1, self.c1 = min(mid[0] + rad, H), min(mid[1] + rad, W)
        self.pace = t.pace[self.r0:self.r1, self.c0:self.c1]
        self.catch = t.catch[self.r0:self.r1, self.c0:self.c1]
        self.typ = rules.get('typ', 'terrang')
        if self.typ == 'ledstang':
            start_ctl = self._nearest_node(start, 'Start')
            finish_ctl = self._nearest_node(finish, 'Mål')
        else:
            start_ctl = Control(start, 'Start', False)
            finish_ctl = Control(finish, 'Mål', False)
        self.cands = self._candidates()
        self.pts = self.cands + [start_ctl, finish_ctl]
        self.S, self.F = len(self.cands), len(self.cands) + 1
        self.xy = np.array([c.rc for c in self.pts], float) * self.res
        self._costs()

    # ---------- kandidater ----------
    def _inwin(self, rc):
        return self.r0 + 5 <= rc[0] < self.r1 - 5 and self.c0 + 5 <= rc[1] < self.c1 - 5

    def _nearest_node(self, rc, label):
        G = self.t.graph
        best = min(G.nodes, key=lambda n: (G.nodes[n]['rc'][0] - rc[0]) ** 2 + (G.nodes[n]['rc'][1] - rc[1]) ** 2)
        d = math.dist(G.nodes[best]['rc'], rc) * self.res
        lim = self.R.get('start_mal_max_fran_stig_m', 40)
        if d > lim:
            # lägg till punkten på närmaste stigsträcka genom att använda närmaste nod ändå, men varna
            self.log(f'Obs: {label} ligger {d:.0f} m från närmaste stigkorsning; använder korsningen.')
        return Control(G.nodes[best]['rc'], label, True, node=best)

    def _candidates(self):
        t, R = self.t, self.R
        G = t.graph
        out = []
        for n in G.nodes:
            rc = G.nodes[n]['rc']
            if G.degree(n) >= 3 and not G.nodes[n]['bigroad'] and self._inwin(rc):
                out.append(Control(rc, G.nodes[n]['desc'], True, node=n))
        if self.typ == 'terrang':
            allowed = set(R.get('kontrollforemal', []))
            tyd = R.get('tydlighet', {})
            iso = tyd.get('inget_likadant_foremal_inom_m', 50)
            maxp = tyd.get('max_tempo_vid_kontroll', 1.5)
            feats = [f for f in t.features if self._inwin(f['rc'])]
            from .symbols import SAME_KIND
            for f in feats:
                if f['kind'] not in allowed:
                    continue
                same = SAME_KIND.get(f['kind'], (f['kind'],))
                close = sum(1 for g in feats if g['kind'] in same and math.dist(g['rc'], f['rc']) * self.res < iso)
                if close > 1:
                    continue
                p = t.pace[f['rc']]
                if not np.isfinite(p) or p > maxp:
                    continue
                out.append(Control(f['rc'], f['desc'], False))
        keep = []
        for c in out:                                  # gallra: minst 15 m mellan kandidater
            if all(math.dist(c.rc, k.rc) * self.res >= 15 for k in keep):
                keep.append(c)
        self.log(f'{len(keep)} kontrollkandidater i området')
        return keep

    # ---------- avstånd ----------
    def _costs(self):
        N = len(self.pts)
        self.C = np.full((N, N), np.inf, np.float32)
        local = [(c.rc[0] - self.r0, c.rc[1] - self.c0) for c in self.pts]
        lim = self.R['stracka_m']['max'] * 2.2 / self.res
        for i, p in enumerate(local):
            m = MCP_Geometric(self.pace)
            cost, _ = m.find_costs([p], max_cumulative_cost=lim * (3 if i >= self.S else 1))
            self.C[i] = [cost[q] * self.res for q in local]
        self.C = np.minimum(self.C, self.C.T)        # symmetri
        if self.typ == 'ledstang':
            G = self.t.graph
            nodes = [c.node for c in self.pts]
            self.gd, self.gp = {}, {}
            for i, n in enumerate(nodes):
                d, p = nx.single_source_dijkstra(G, n, weight='len', cutoff=self.R['stracka_m']['max'] * 2.5)
                self.gd[i] = {j: d[m] for j, m in enumerate(nodes) if m in d}
                self.gp[i] = {j: p[m] for j, m in enumerate(nodes) if m in p}

    def eu(self, a, b):
        return float(np.hypot(*(self.xy[a] - self.xy[b])))

    # ---------- regler per sträcka ----------
    def decisions(self, a, b):
        G = self.t.graph
        return sum(1 for n in self.gp[a][b][1:-1] if G.degree(n) >= 3)

    def _catching(self, a, b):
        if self.pts[b].on_path or b >= self.S:
            return True
        U = self.R.get('uppfangare', {})
        rng, half = U.get('max_avstand_m', 120), math.radians(U.get('sektor_grader', 70) / 2)
        u = (self.xy[b] - self.xy[a]) / max(self.eu(a, b), 1)
        hits = 0; rays = np.linspace(-half, half, 7)
        for r in rays:
            v = np.array([u[0] * math.cos(r) - u[1] * math.sin(r), u[0] * math.sin(r) + u[1] * math.cos(r)])
            for d in range(10, rng, 5):
                y, x = ((self.xy[b] + v * d) / self.res).astype(int) - (self.r0, self.c0)
                if 0 <= y < self.catch.shape[0] and 0 <= x < self.catch.shape[1] and self.catch[y, x]:
                    hits += 1; break
        return hits / len(rays) >= U.get('min_tackning', 0.7)

    def _attack(self, a, b):
        if self.pts[b].on_path or b >= self.S:
            return True
        u = (self.xy[a] - self.xy[b]) / max(self.eu(a, b), 1)
        for d in range(30, self.R.get('inlasningspunkt_max_m_fore', 200), 5):
            for off in (-30, -15, 0, 15, 30):
                p = self.xy[b] + u * d + np.array([-u[1], u[0]]) * off
                y, x = (p / self.res).astype(int) - (self.r0, self.c0)
                if 0 <= y < self.catch.shape[0] and 0 <= x < self.catch.shape[1] and self.catch[y, x]:
                    return True
        return False

    def leg_ok(self, a, b, last=False):
        key = (a, b, last)
        if key in self._ok:
            return self._ok[key]
        R = self.R; e = self.eu(a, b)
        lo, hi = (R['mal_fran_sista_m']['min'], R['mal_fran_sista_m']['max']) if last else \
                 (R['stracka_m']['min'], R['stracka_m']['max'])
        ok = lo <= e <= hi and np.isfinite(self.C[a, b])
        if ok and self.typ == 'ledstang':
            ok = (b in self.gd[a] and self.gd[a][b] <= R.get('max_omvag', 1.8) * e
                  and self.decisions(a, b) <= R.get('max_valsituationer_per_stracka', 3))
        elif ok:
            ok = self.C[a, b] <= R.get('max_omvag', 1.9) * e * 0.8 + 200 and self._catching(a, b) and self._attack(a, b)
        self._ok[key] = ok
        return ok

    def angle(self, a, b, c):
        v1 = self.xy[a] - self.xy[b]; v2 = self.xy[c] - self.xy[b]
        return math.degrees(math.acos(np.clip(v1 @ v2 / np.linalg.norm(v1) / np.linalg.norm(v2), -1, 1)))

    # ---------- poäng ----------
    def _edges(self, a, b):
        p = self.gp[a][b]
        return {frozenset(e) for e in zip(p, p[1:])}

    def score(self, seq):
        R = self.R
        legs = [self.eu(a, b) for a, b in zip(seq, seq[1:])]
        tot = sum(legs)
        s = -abs(tot - R['banlangd_m']['mal']) / 60
        w = R.get('poang', {})
        s += w.get('variation_strackor', 0.5) * np.std(legs) / 60
        s += w.get('terrangkontroll', 0) * sum(1 for n in seq[1:-1] if not self.pts[n].on_path)
        s += 0.4 * len({self.pts[n].desc for n in seq[1:-1]})
        if self.typ == 'ledstang':
            used = [self._edges(a, b) for a, b in zip(seq, seq[1:])]
            G = self.t.graph
            shared = sum(G[u][v]['len'] for i in range(len(used)) for j in range(i + 1, len(used))
                         for u, v in (tuple(e) for e in used[i] & used[j]))
            s -= shared / 40                               # samma stig flera gånger
        def cross(p1, p2, p3, p4):
            d = lambda a, b, c: (c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])
            return d(p1, p2, p3) * d(p1, p2, p4) < 0 and d(p3, p4, p1) * d(p3, p4, p2) < 0
        L = list(zip(seq, seq[1:]))
        def segdist(p1, p2, p3, p4):
            def pd(p, a, b):
                ab = b - a; t = np.clip((p - a) @ ab / max(ab @ ab, 1e-9), 0, 1); return np.linalg.norm(p - a - t * ab)
            return min(pd(p1, p3, p4), pd(p2, p3, p4), pd(p3, p1, p2), pd(p4, p1, p2))
        near = self.R.get('min_avstand_ej_i_foljd_m', 150)
        s -= 1.5 * sum(self.eu(seq[i], seq[j]) < near for i in range(1, len(seq) - 1) for j in range(i + 2, len(seq) - 1))
        s -= 4 * sum(segdist(self.xy[a], self.xy[b], self.xy[c], self.xy[d]) < 40
                     for i, (a, b) in enumerate(L) for c, d in L[i + 2:])
        s -= 4 * sum(cross(self.xy[a], self.xy[b], self.xy[c], self.xy[d]) for i, (a, b) in enumerate(L) for c, d in L[i + 2:])
        return s

    # ---------- giltighet och förbättring ----------
    def valid(self, seq):
        R = self.R
        minsep, minturn = R.get('min_avstand_mellan_kontroller_m', 60), R.get('min_vinkel_grader', 35)
        if len(set(seq)) != len(seq):
            return False
        for i, (a, b) in enumerate(zip(seq, seq[1:])):
            if not self.leg_ok(a, b, last=(b == self.F)):
                return False
        for a, b, c in zip(seq, seq[1:], seq[2:]):
            if self.angle(a, b, c) < minturn:
                return False
        mids = seq[1:-1]
        for i in range(len(mids)):
            if self.eu(mids[i], self.S) < minsep or self.eu(mids[i], self.F) < minsep:
                return False
            for j in range(i + 1, len(mids)):
                if self.eu(mids[i], mids[j]) < minsep:
                    return False
        tot = sum(self.eu(a, b) for a, b in zip(seq, seq[1:]))
        return R['banlangd_m']['min'] <= tot <= R['banlangd_m']['max']

    def improve(self, seq, rnd, rounds=4):
        best, bs = list(seq), self.score(seq)
        for _ in range(rounds):
            changed = False
            for pos in range(1, len(best) - 1):
                trial_c = rnd.sample(self._cand, min(60, len(self._cand)))
                for c in trial_c:
                    if c in best:
                        continue
                    t = best[:pos] + [c] + best[pos + 1:]
                    if self.valid(t):
                        sc = self.score(t)
                        if sc > bs:
                            best, bs, changed = t, sc, True
            for i in range(1, len(best) - 2):          # vänd ett delstycke (2-opt)
                for j in range(i + 1, len(best) - 1):
                    t = best[:i] + best[i:j + 1][::-1] + best[j + 1:]
                    if self.valid(t):
                        sc = self.score(t)
                        if sc > bs:
                            best, bs, changed = t, sc, True
            if not changed:
                break
        return bs, best

    # ---------- sökning ----------
    def search(self, n=3, iters=20000, seed=0):
        R = self.R; rnd = random.Random(seed); self._ok = {}
        found = []
        lo_n, hi_n = R['antal_kontroller']['min'], R['antal_kontroller']['max']
        minsep, minturn = R.get('min_avstand_mellan_kontroller_m', 60), R.get('min_vinkel_grader', 35)
        legmax = R['stracka_m']['max']
        cand = [c for c in range(self.S)
                if self.eu(c, self.S) >= minsep and self.eu(c, self.F) >= minsep]
        for _ in range(iters):
            ncon = rnd.randint(lo_n, hi_n); seq = [self.S]; ok = True
            for k in range(ncon):
                last = seq[-1]; remaining = ncon - k
                opts = [c for c in cand if c not in seq and self.leg_ok(last, c)
                        and all(self.eu(c, m) >= minsep for m in seq)
                        and (len(seq) < 2 or self.angle(seq[-2], last, c) >= minturn)
                        and self.eu(c, self.F) <= legmax * remaining + R['mal_fran_sista_m']['max']]
                if not opts:
                    ok = False; break
                # styr mot mållängden: kvarvarande budget ska räcka till kvarvarande sträckor
                used = sum(self.eu(x, y) for x, y in zip(seq, seq[1:]))
                per = R['banlangd_m']['mal'] / (ncon + 1)
                wts = []
                for c in opts:
                    left = R['banlangd_m']['mal'] - used - self.eu(last, c)
                    want = per * remaining                     # kvar efter c: remaining sträckor
                    pen = abs(left - want) / per + max(0, self.eu(c, self.F) - left) / per * 3
                    wts.append(math.exp(-0.5 * pen) + 0.02)
                seq.append(rnd.choices(opts, weights=wts)[0])
            if not ok or not self.leg_ok(seq[-1], self.F, last=True):
                continue
            if len(seq) >= 2 and self.angle(seq[-2], seq[-1], self.F) < minturn:
                continue
            seq.append(self.F)
            tot = sum(self.eu(a, b) for a, b in zip(seq, seq[1:]))
            if not R['banlangd_m']['min'] <= tot <= R['banlangd_m']['max']:
                continue
            found.append((self.score(seq), seq))
        found.sort(key=lambda x: -x[0])
        self.log(f'{len(found)} giltiga banor ({len({frozenset(q) for _, q in found})} unika), förbättrar de bästa')
        self._cand = cand
        uniq, seen = [], set()
        for sc, seq in found:
            k = frozenset(seq)
            if k not in seen:
                seen.add(k); uniq.append((sc, seq))
        top = uniq[:max(12, n * 4)]
        found = sorted((self.improve(seq, rnd) for _, seq in top), key=lambda x: -x[0])
        picked = []
        for sc, seq in found:                      # olika förslag: högst hälften gemensamma kontroller
            s = set(seq[1:-1])
            if all(len(s & set(p[1][1:-1])) <= len(s) / 2 for p in picked):
                picked.append((sc, seq))
            if len(picked) == n:
                break
        self.log(f'{len(picked)} förslag valda')
        return [Course(level=R['niva'], controls=[self.pts[i] for i in seq], score=round(sc, 2)) for sc, seq in picked]


def plan(t: Terrain, rules: dict, start_mm, finish_mm, n=3, iters=20000, seed=0, log=print):
    """Ta fram n förslag. Fler kandidater analyseras och rangordnas om med vägval."""
    from .analysis import analyse
    courses = Planner(t, rules, start_mm, finish_mm, log=log).search(n=n * 3, iters=iters, seed=seed)
    w = rules.get('poang', {}).get('vagval', 0)
    for c in courses:
        analyse(t, c, rules)
        c.score = round(c.score + w * sum(1 for l in c.legs if l['vagval']), 2)
    courses.sort(key=lambda c: -c.score)
    return courses[:n]
