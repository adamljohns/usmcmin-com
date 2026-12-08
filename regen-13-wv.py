#!/usr/bin/env python3
"""Regenerate ONLY the 13 WV officials' profile pages (day-wv-citations-apply).
Mirrors generate-profiles.py's main() exactly (nav_map/rank_map computed over
the FULL dataset for correctness) but writes files for only these 13 slugs,
instead of all 9767 candidates."""
import json
import os
import sys
import importlib.util

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
spec = importlib.util.spec_from_file_location('genprof', os.path.join(ROOT, 'generate-profiles.py'))
genprof = importlib.util.module_from_spec(spec)
spec.loader.exec_module(genprof)

TARGET_SLUGS = {
    'chris-rose', 'trenton-barnhart', 'jason-barrett', 'ben-queen', 'roy-cooper',
    'bill-hamilton', 'tom-willis', 'rupie-phillips', 'jack-woodrum', 'bill-bell',
    'betsy-kelly', 'donald-lee-bennett', 'mickey-petitto',
}


def main():
    data_path = os.path.join(ROOT, 'data', 'scorecard.json')
    candidates_dir = os.path.join(ROOT, 'candidates')
    with open(data_path) as f:
        data = json.load(f)
    categories = data['categories']
    meta = data['meta']

    elections_path = os.path.join(ROOT, 'data', 'elections.json')
    if os.path.exists(elections_path):
        with open(elections_path) as f:
            meta = dict(meta)
            meta['_elections_data'] = json.load(f)

    nav_map = genprof.compute_nav_groups(data['candidates'], categories)

    rank_rows = []
    for c in data['candidates']:
        scores = c.get('scores') or {}
        any_scored = any(isinstance(v, list) and any(a is True or a is False for a in v) for v in scores.values())
        if not any_scored:
            continue
        tot = genprof.calc_total(scores, categories, genprof.classify_office_tier(c) or 'federal')['score']
        adj = sum((info.get('delta') or 0) for info in ((c.get('profile') or {}).get('score_adjustments') or {}).values())
        rank_rows.append((c.get('slug'), tot + adj))
    rank_rows.sort(key=lambda r: -r[1])
    rank_map = {}
    for i, (slug, _) in enumerate(rank_rows):
        rank_map[slug] = (i + 1, len(rank_rows))
    meta['_rank_map'] = rank_map
    meta['_slug_to_name'] = {c.get('slug'): c.get('name') for c in data['candidates'] if c.get('slug') and c.get('name')}

    written = []
    for candidate in data['candidates']:
        slug = candidate.get('slug', '')
        if slug not in TARGET_SLUGS or candidate.get('state') != 'WV':
            continue
        state = (candidate.get('state', 'VA') or 'VA').lower()
        state_dir = os.path.join(candidates_dir, state)
        os.makedirs(state_dir, exist_ok=True)
        nav = nav_map.get(candidate.get('id'))
        html = genprof.generate_profile(candidate, categories, meta, nav=nav)
        filepath = os.path.join(state_dir, f'{slug}.html')
        with open(filepath, 'w') as f:
            f.write(html)
        written.append(filepath)

    print(f'Regenerated {len(written)} of {len(TARGET_SLUGS)} target pages:')
    for p in written:
        print(' ', p)


if __name__ == '__main__':
    main()
