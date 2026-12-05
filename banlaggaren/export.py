"""Export till IOF XML 3.0 (CourseData) och JSON."""
from __future__ import annotations

import json
from xml.sax.saxutils import escape


def iof_xml(t, courses, event='Banläggaren') -> str:
    x = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<CourseData xmlns="http://www.orienteering.org/datastandard/3.0" iofVersion="3.0" creator="Banläggaren">',
         f'<Event><Name>{escape(event)}</Name></Event>', '<RaceCourseData>', f'<Map><Scale>{int(t.scale)}</Scale></Map>']
    ids = {}
    nxt = 31
    for c in courses:
        for i, ct in enumerate(c.controls):
            if ct.rc in ids:
                continue
            if i == 0:
                cid, typ = f'S{sum(1 for v in ids.values() if v[0].startswith("S")) + 1}', 'Start'
            elif i == len(c.controls) - 1:
                cid, typ = f'F{sum(1 for v in ids.values() if v[0].startswith("F")) + 1}', 'Finish'
            else:
                cid, typ = str(nxt), 'Control'; nxt += 1
            ids[ct.rc] = (cid, typ)
            mx, my = t.cell_to_mm(*ct.rc)
            x.append(f'<Control type="{typ}"><Id>{cid}</Id><MapPosition x="{mx}" y="{my}" unit="mm"/></Control>')
    for k, c in enumerate(courses):
        length = int(sum(l['fagelvag_m'] for l in c.legs)) if c.legs else 0
        x.append(f'<Course><Name>{escape(c.level.capitalize())} {chr(65 + k)}</Name><Length>{length}</Length><Climb>0</Climb>')
        for ct in c.controls:
            cid, typ = ids[ct.rc]
            x.append(f'<CourseControl type="{typ}"><Control>{cid}</Control></CourseControl>')
        x.append('</Course>')
    x += ['</RaceCourseData>', '</CourseData>']
    return '\n'.join(x)


def to_json(t, course) -> str:
    return json.dumps({
        'niva': course.level, 'poang': course.score,
        'kontroller': [{'beskrivning': ct.desc, 'karta_mm': t.cell_to_mm(*ct.rc)} for ct in course.controls],
        'strackor': [{k: v for k, v in l.items() if k not in ('rutt', 'alt_rutt')} for l in course.legs],
        'varningar': getattr(course, 'warnings', []),
    }, ensure_ascii=False, indent=1)
