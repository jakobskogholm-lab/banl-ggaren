"""Läser regler per svårighetsgrad från regler/<nivå>.yaml."""
from __future__ import annotations

import os

import yaml

RULES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'regler')


def available():
    return sorted(f[:-5] for f in os.listdir(RULES_DIR) if f.endswith('.yaml'))


def load_rules(level: str, length_m: float | None = None, rules_dir: str = RULES_DIR) -> dict:
    path = os.path.join(rules_dir, f'{level}.yaml')
    if not os.path.exists(path):
        raise ValueError(f'Inga regler för "{level}". Finns: {", ".join(available())}')
    r = yaml.safe_load(open(path, encoding='utf-8'))
    if length_m:                                    # användarens längd ersätter standard, ±10 %
        r['banlangd_m'] = {'min': length_m * 0.9, 'mal': length_m, 'max': length_m * 1.1}
        base = r.get('antal_kontroller', {'min': 8, 'max': 10})
        per_km = (base['min'] + base['max']) / 2 / (r.get('standardlangd_m', length_m) / 1000)
        n = max(4, round(per_km * length_m / 1000))
        r['antal_kontroller'] = {'min': max(3, n - 1), 'max': n + 1}
    return r
