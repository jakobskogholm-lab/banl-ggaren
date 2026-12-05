"""ISOM 2017-symboler grupperade efter vad de betyder för löpbarhet och banläggning."""


def codes(*nums):
    return {int(round(n * 1000)) for n in nums}


AREAS = {
    'open':     codes(401, 402, 402.001, 412),
    'rough':    codes(403, 404, 404.001),
    'g1':       codes(406, 407),
    'g2':       codes(408, 409),
    'g3':       codes(410),
    'marsh':    codes(308, 310),
    'marsh_x':  codes(307, 307.001),
    'water':    codes(301, 301.001, 301.004, 301.005, 302, 302.001),
    'paved':    codes(501, 501.001),
    'build':    codes(521, 522),
    'forbid':   codes(520.002, 520.004, 709),
    'rockopen': codes(213, 214, 214.001, 214.002),
}

LINES = {   # namn: (koder, bredd i celler)
    'roadbig':   (codes(502.001, 502.002), 3),
    'road':      (codes(503, 504), 2),
    'path':      (codes(505, 505.001, 505.003, 506, 506.003, 508, 508.009), 2),
    'pathfaint': (codes(507), 1),
    'stream':    (codes(304, 305, 306), 1),
    'cliff':     (codes(201.001, 201.002, 201.003), 2),
    'fence':     (codes(518, 509, 509.001), 2),     # opasserbart staket, järnväg
    'fence_ok':  (codes(516, 513), 1),
    'bridge':    (codes(512), 2),
}

# Relativt tempo (1 = vanlig lättlöpt skog). Ordning spelar roll: senare skriver över.
PACE = [
    ('rough', 0.85), ('open', 0.75), ('rockopen', 0.85), ('marsh', 1.4),
    ('g1', 1.6), ('g2', 2.6), ('g3', 6.0),
    ('pathfaint', 0.8), ('path', 0.6), ('road', 0.6), ('roadbig', 0.65), ('bridge', 0.6),
]
BLOCKED = ['water', 'marsh_x', 'build', 'forbid', 'cliff', 'fence']
TRAILS = ['path', 'road', 'roadbig', 'pathfaint']   # stigar/vägar går igenom hinder (t.ex. tomtmark)

# Punktföremål som kan bli kontroller
FEATURES = {
    205: 'Stor sten', 204: 'Sten', 115: 'Speciellt terrängföremål', 526: 'Röse', 523: 'Ruin',
    203: 'Stenbrott', 417: 'Särpräglat träd', 418: 'Särpräglat träd', 311: 'Brunn',
    109: 'Kulle', 110: 'Kulle', 111: 'Grop', 112: 'Grop', 303: 'Vattenhål',
}
SAME_KIND = {109: (109, 110), 110: (109, 110), 111: (111, 112), 112: (111, 112)}

# Symboler som visar kartans faktiska terräng (för att hitta utbredningen och hoppa över teckenförklaring)
EXTENT = codes(101, 102)   # höjdkurvor; utbredning = där 95 % av kurvpunkterna finns, plus marginal
