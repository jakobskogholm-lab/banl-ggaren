"""Ritar ett kartutsnitt med banan påtryckt (ISOM 2017-mått) och valfritt vägval."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .ocad import OcadMap, rings
from .symbols import codes as c

YEL = (255, 186, 54); LYEL = (255, 221, 154); G1 = (197, 255, 185); G2 = (139, 255, 116); G3 = (61, 230, 23)
BLUE = (0, 150, 230); BROWN = (190, 105, 40); BLACK = (0, 0, 0); PURP = (170, 40, 170)


def _font(size):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 'DejaVuSans-Bold.ttf', 'arialbd.ttf', 'Arial Bold.ttf'):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


class MapRenderer:
    def __init__(self, m: OcadMap, t, bbox_cells, m_per_px=0.6):
        """bbox_cells = (r0, c0, r1, c1) i terrängmodellens celler."""
        self.m, self.t = m, t
        r0, c0, r1, c1 = bbox_cells
        self.xL = t.X0 + c0 * t.U; self.yT = t.Y1 - r0 * t.U
        self.k = (1e-5 * m.scale) / m_per_px          # px per pappersenhet
        self.mpp = m_per_px
        self.W = int((c1 - c0) * t.res / m_per_px); self.H = int((r1 - r0) * t.res / m_per_px)
        self.r0, self.c0 = r0, c0

    def tf(self, x, y):
        return ((x - self.xL) * self.k, (self.yT - y) * self.k)

    def cell(self, rc):
        r, c = rc
        return ((c - self.c0 + 0.5) * self.t.res / self.mpp, (r - self.r0 + 0.5) * self.t.res / self.mpp)

    def base(self):
        W, H = self.W, self.H
        img = Image.new('RGB', (W, H), 'white'); dr = ImageDraw.Draw(img)
        vis = []
        for o in self.m.objects:
            if not o.pts:
                continue
            sample = o.pts[::max(1, len(o.pts) // 8)] + o.pts[-1:]
            if any(-60 < u < W + 60 and -60 < v < H + 60 for u, v in (self.tf(x, y) for x, y, _, _ in sample)):
                vis.append(o)
            elif o.otp == 3:   # stora ytor som täcker utsnittet
                xs = [self.tf(x, y) for x, y, _, _ in o.pts]
                us = [p[0] for p in xs]; vs = [p[1] for p in xs]
                if min(us) < W and max(us) > 0 and min(vs) < H and max(vs) > 0:
                    vis.append(o)

        def area(cs, col):
            for o in vis:
                if o.sym in cs and o.otp == 3:
                    rs = [r for r in rings(o, self.tf) if len(r) >= 3]
                    if not rs:
                        continue
                    mask = np.zeros((H, W), bool)
                    for r in rs:
                        t = Image.new('1', (W, H), 0); ImageDraw.Draw(t).polygon(r, fill=1)
                        mask ^= np.array(t)
                    img.paste(col, mask=Image.fromarray(mask.astype(np.uint8) * 255))

        def line(cs, col, w, dash=None):
            for o in vis:
                if o.sym in cs and o.otp in (2, 3):
                    for r in rings(o, self.tf):
                        if not dash:
                            dr.line(r, fill=col, width=w, joint='curve'); continue
                        acc = 0
                        for (x0, y0), (x1, y1) in zip(r, r[1:]):
                            seg = math.hypot(x1 - x0, y1 - y0); s = 0
                            while s < seg:
                                s2 = min(seg, s + 2)
                                if (acc + s) % sum(dash) < dash[0]:
                                    dr.line([(x0 + (x1 - x0) * s / seg, y0 + (y1 - y0) * s / seg),
                                             (x0 + (x1 - x0) * s2 / seg, y0 + (y1 - y0) * s2 / seg)], fill=col, width=w)
                                s = s2
                            acc += seg

        def dots(cs, col, rad):
            for o in vis:
                if o.sym in cs:
                    x, y = self.tf(*o.pts[0][:2]); dr.ellipse([x - rad, y - rad, x + rad, y + rad], fill=col)

        area(c(403, 404, 404.001), LYEL); area(c(401, 402, 402.001, 412), YEL)
        area(c(213, 214, 214.001, 214.002), (215, 215, 215))
        area(c(406, 407), G1); area(c(408, 409), G2); area(c(410), G3)
        area(c(308, 310), (190, 225, 255)); area(c(307, 307.001), (120, 180, 255))
        area(c(301, 301.001, 301.004, 301.005, 302, 302.001), BLUE)
        area(c(501, 501.001), (225, 200, 165)); area(c(520.002, 520.004, 709), (200, 150, 200))
        line(c(101), BROWN, 2); line(c(102), BROWN, 1); line(c(103), BROWN, 1, dash=(6, 3)); line(c(105), BROWN, 2)
        line(c(304, 305), BLUE, 2); line(c(306), BLUE, 1, dash=(5, 3)); line(c(309), BLUE, 2, dash=(3, 3))
        line(c(415, 416), BLACK, 1, dash=(2, 3))
        area(c(521, 522), (70, 70, 70))
        line(c(201.001, 201.002, 201.003, 202.001), BLACK, 2)
        line(c(502.001, 502.002), BLACK, 7); line(c(502.001, 502.002), (225, 170, 110), 5)
        line(c(503), BLACK, 4); line(c(504), BLACK, 3, dash=(14, 4))
        line(c(505, 505.001, 505.003), BLACK, 3, dash=(14, 4)); line(c(506, 506.003, 508, 508.009), BLACK, 2, dash=(10, 4))
        line(c(507), BLACK, 2, dash=(5, 5))
        line(c(510), BLACK, 1); line(c(516, 518, 513), BLACK, 2); line(c(509, 509.001), BLACK, 4)
        dots(c(204, 204.001, 207), BLACK, 2); dots(c(205), BLACK, 4); dots(c(109, 110), BROWN, 2); dots(c(112, 111), (140, 60, 20), 2)
        dots(c(418, 417), (30, 170, 30), 4); dots(c(526, 531, 523.001, 115), BLACK, 3)
        return img

    def overprint(self, img, course, routes=False):
        mm = lambda v: v * (self.m.scale / 1000) / self.mpp       # mm på kartan -> px
        pts = [self.cell(ct.rc) for ct in course.controls]
        r = mm(2.5); lw = max(3, int(mm(0.35)))
        over = Image.new('RGBA', img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(over)
        if routes and course.legs:
            for leg in course.legs:
                od.line([self.cell(p) for p in leg['rutt']], fill=(0, 110, 255, 220), width=5)
                if leg.get('alt_rutt'):
                    od.line([self.cell(p) for p in leg['alt_rutt']], fill=(230, 60, 0, 220), width=4)
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1; ux, uy = (b[0] - a[0]) / d, (b[1] - a[1]) / d
            s0 = mm(3.5) if i == 0 else r
            s1 = mm(3.5) if i == len(pts) - 2 else r
            if d > s0 + s1:
                od.line([(a[0] + ux * s0, a[1] + uy * s0), (b[0] - ux * s1, b[1] - uy * s1)], fill=PURP + (255,), width=lw)
        sx, sy = pts[0]; a1 = math.atan2(pts[1][1] - sy, pts[1][0] - sx); ts = mm(6) / math.sqrt(3)
        od.polygon([(sx + ts * math.cos(a1 + k * 2 * math.pi / 3), sy + ts * math.sin(a1 + k * 2 * math.pi / 3)) for k in range(3)],
                   outline=PURP + (255,), width=lw)
        font = _font(int(mm(4)))

        def segd(p, a, b):
            p, a, b = map(np.array, (p, a, b)); t = np.clip((p - a) @ (b - a) / max((b - a) @ (b - a), 1e-9), 0, 1)
            return np.linalg.norm(p - (a + t * (b - a)))
        for k, (x, y) in enumerate(pts[1:-1], 1):
            od.ellipse([x - r, y - r, x + r, y + r], outline=PURP + (255,), width=lw)
            best = None
            for ang in range(0, 360, 20):
                q = (x + math.cos(math.radians(ang)) * r * 2.1, y + math.sin(math.radians(ang)) * r * 2.1)
                dmin = min(min(math.dist(q, m) for m in pts), 0.8 * min(segd(q, a, b) for a, b in zip(pts, pts[1:])))
                if best is None or dmin > best[0]:
                    best = (dmin, q)
            od.text(best[1], str(k), fill=PURP + (255,), font=font, anchor='mm')
        x, y = pts[-1]
        for rr in (mm(2.5), mm(3.5)):
            od.ellipse([x - rr, y - rr, x + rr, y + rr], outline=PURP + (255,), width=lw)
        return Image.alpha_composite(img.convert('RGBA'), over).convert('RGB')


def course_bbox(t, courses, pad_m=180):
    rc = np.array([ct.rc for c in courses for ct in c.controls])
    pad = int(pad_m / t.res)
    r0, c0 = rc.min(0) - pad; r1, c1 = rc.max(0) + pad
    return max(r0, 0), max(c0, 0), min(r1, t.shape[0]), min(c1, t.shape[1])
