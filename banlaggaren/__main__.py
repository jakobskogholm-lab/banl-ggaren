"""Kommandorad: python -m banlaggaren ...

Exempel:
  python -m banlaggaren info karta.ocd
  python -m banlaggaren lagg karta.ocd --niva orange --langd 3000 \\
      --start -396.2,-386.9 --mal -404.1,-387.5 --forslag 3 --ut resultat/
Start och mål anges i kartans koordinater i millimeter (samma som OCAD visar
och som IOF XML använder).
"""
from __future__ import annotations

import argparse
import os
import time

from . import rules as rules_mod
from .analysis import summary
from .export import iof_xml, to_json
from .ocad import load
from .planner import plan
from .render import MapRenderer, course_bbox
from .terrain import load_terrain


def _pt(s):
    x, y = s.split(',')
    return float(x), float(y)


def cmd_info(a):
    m = load(a.karta)
    t = load_terrain(a.karta, cache_dir=a.cache)
    print(f'OCAD {m.version}, skala 1:{m.scale:.0f}, {len(m.objects)} objekt, {len(m.symbols)} symboler')
    print(f'Terrängmodell {t.shape[1]}×{t.shape[0]} celler, {len(t.features)} punktföremål')
    r, c = t.shape
    print('Kartans hörn i mm: ', t.cell_to_mm(0, 0), t.cell_to_mm(r - 1, c - 1))
    print('Nivåer:', ', '.join(rules_mod.available()))


def cmd_lagg(a):
    t0 = time.time()
    R = rules_mod.load_rules(a.niva, a.langd)
    t = load_terrain(a.karta, cache_dir=a.cache)
    finish = _pt(a.mal) if a.mal else _pt(a.start)
    courses = plan(t, R, _pt(a.start), finish, n=a.forslag, iters=a.iterationer, seed=a.seed)
    if not courses:
        print('Ingen bana hittades. Prova en annan start, längd eller fler iterationer.')
        return
    os.makedirs(a.ut, exist_ok=True)
    m = load(a.karta)
    rend = MapRenderer(m, t, course_bbox(t, courses))
    base = rend.base()
    for k, c in enumerate(courses):
        tag = f'{a.niva}_{chr(65 + k)}'
        rend.overprint(base, c).save(os.path.join(a.ut, f'{tag}.png'))
        rend.overprint(base, c, routes=True).save(os.path.join(a.ut, f'{tag}_vagval.png'))
        open(os.path.join(a.ut, f'{tag}.json'), 'w', encoding='utf-8').write(to_json(t, c))
        print(f'Förslag {chr(65 + k)}: {summary(c)}  (poäng {c.score})')
        for w in c.warnings:
            print('   varning:', w)
    open(os.path.join(a.ut, f'{a.niva}_banor_IOF3.xml'), 'w', encoding='utf-8').write(iof_xml(t, courses))
    print(f'Klart på {time.time() - t0:.0f} s. Filer i {a.ut}')


def main():
    p = argparse.ArgumentParser(prog='banlaggaren', description='Lägger orienteringsbanor från en OCAD-karta.')
    p.add_argument('--cache', default='.cache', help='mapp för sparade terrängmodeller')
    sub = p.add_subparsers(dest='cmd', required=True)
    i = sub.add_parser('info', help='visa fakta om kartan och bygg terrängmodellen')
    i.add_argument('karta')
    i.set_defaults(func=cmd_info)
    l = sub.add_parser('lagg', help='lägg banor')
    l.add_argument('karta')
    l.add_argument('--niva', default='orange', help='vit, orange, ... (filer i regler/)')
    l.add_argument('--langd', type=float, help='banlängd i meter fågelväg')
    l.add_argument('--start', required=True, help='x,y i kartmillimeter')
    l.add_argument('--mal', help='x,y i kartmillimeter (utelämna för mål vid start)')
    l.add_argument('--forslag', type=int, default=3)
    l.add_argument('--iterationer', type=int, default=20000)
    l.add_argument('--seed', type=int, default=0)
    l.add_argument('--ut', default='resultat')
    l.set_defaults(func=cmd_lagg)
    a = p.parse_args()
    a.func(a)


if __name__ == '__main__':
    main()
