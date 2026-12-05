"""Läsare för OCAD 11/12-kartor (.ocd).

Koordinater i filen är i 0,01 mm på papperet. De lägsta 8 bitarna i varje
koordinat är flaggor (bézierpunkter, hål i ytor m.m.).
"""
from __future__ import annotations

import struct
from dataclasses import dataclass, field


@dataclass
class OcadObject:
    sym: int            # symbolnummer * 1000, t.ex. 401000 = 401.0
    otp: int            # 1 punkt, 2 linje, 3 yta, 4/5 text
    pts: list           # [(x, y, xflag, yflag), ...] i 0,01 mm
    ang: int = 0

    @property
    def code(self) -> float:
        return self.sym / 1000


@dataclass
class OcadMap:
    path: str
    version: int
    scale: float
    symbols: dict = field(default_factory=dict)   # sym -> (otp, namn)
    objects: list = field(default_factory=list)
    georef: dict = field(default_factory=dict)    # x, y (verkliga), a (vinkel)


def _strings(d: bytes) -> dict:
    out = {}
    pos = struct.unpack_from('<i', d, 32)[0]
    while pos:
        nxt = struct.unpack_from('<i', d, pos)[0]
        for i in range(256):
            p, ln, typ, _ = struct.unpack_from('<iiii', d, pos + 4 + 16 * i)
            if p and typ not in out:
                out[typ] = d[p:p + ln].split(b'\x00')[0].decode('latin-1', 'replace')
        pos = nxt
    return out


def _params(s: str) -> dict:
    out = {}
    for part in s.split('\t')[1:]:
        if part:
            out[part[0]] = part[1:]
    return out


def load(path: str) -> OcadMap:
    d = open(path, 'rb').read()
    mark, = struct.unpack_from('<h', d, 0)
    if mark != 0x0CAD:
        raise ValueError(f'{path} är ingen OCAD-fil')
    version, = struct.unpack_from('<h', d, 4)
    if version < 11:
        raise ValueError(f'OCAD {version} stöds inte än (11 och 12 fungerar)')
    sym_pos, obj_pos = struct.unpack_from('<ii', d, 8)

    scale_par = _params(_strings(d).get(1039, ''))
    scale = float(scale_par.get('m', 15000))
    georef = {k: float(scale_par[k]) for k in ('x', 'y', 'a') if k in scale_par}

    m = OcadMap(path=path, version=version, scale=scale, georef=georef)

    pos = sym_pos
    while pos:
        nxt = struct.unpack_from('<i', d, pos)[0]
        for p in struct.unpack_from('<256i', d, pos + 4):
            if p:
                num, otp = struct.unpack_from('<iB', d, p + 4)
                name = d[p + 56:p + 56 + 128].decode('utf-16le', errors='ignore').split('\x00')[0]
                m.symbols[num] = (otp, name)
        pos = nxt

    pos = obj_pos
    while pos:
        nxt = struct.unpack_from('<i', d, pos)[0]
        for i in range(256):
            o = pos + 4 + i * 40
            p, _ln, sym = struct.unpack_from('<iii', d, o + 16)
            otp, _enc, status, _vt = struct.unpack_from('<4B', d, o + 28)
            if not p or status != 1:          # 1 = normalt objekt (ej raderat/dolt)
                continue
            n, = struct.unpack_from('<i', d, p + 44)
            ang, = struct.unpack_from('<h', d, p + 6)
            c = struct.unpack_from('<%di' % (2 * n), d, p + 56)
            pts = [(c[2 * k] >> 8, c[2 * k + 1] >> 8, c[2 * k] & 255, c[2 * k + 1] & 255) for k in range(n)]
            m.objects.append(OcadObject(sym=sym, otp=otp, pts=pts, ang=ang))
        pos = nxt
    return m


def rings(obj: OcadObject, transform, bezier_steps: int = 8):
    """Dela upp ett objekt i ringar (yta: ytterkant + hål) med bézierkurvor utplattade.

    transform(x, y) -> (u, v) i valfritt koordinatsystem.
    """
    out = [[]]
    p = obj.pts
    i = 0
    while i < len(p):
        x, y, fx, fy = p[i]
        if fy & 2 and out[-1]:                 # första punkten i ett hål
            out.append([])
        if fx & 1 and i + 2 < len(p) and out[-1]:   # bézier: två kontrollpunkter + slutpunkt
            a = out[-1][-1]
            b = transform(*p[i][:2]); c = transform(*p[i + 1][:2]); e = transform(*p[i + 2][:2])
            for k in range(1, bezier_steps + 1):
                t = k / bezier_steps; u = 1 - t
                out[-1].append((u**3 * a[0] + 3 * u * u * t * b[0] + 3 * u * t * t * c[0] + t**3 * e[0],
                                u**3 * a[1] + 3 * u * u * t * b[1] + 3 * u * t * t * c[1] + t**3 * e[1]))
            i += 3
            continue
        out[-1].append(transform(x, y))
        i += 1
    return [r for r in out if len(r) >= 2]
