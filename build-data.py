#!/usr/bin/env python3
"""
build-data.py — regenerate data/states/*.json, data/lists/*.json and
data/index.json from the scorecard master (data/scorecard/, read through scorecard_store.py). Also prunes stale entries from scorecard.meta.states
(e.g. the "_metadata" orphan) and refreshes meta.total_candidates and
meta.last_updated to reflect reality.

Run this AFTER any script that touches scorecard.json (add-state-batch.py,
populate-scores.py, enrich-profiles.py, or manual edits). It is the single
source of truth for converting the master scorecard into the per-state files
that citizen.html and the profile pages read at runtime.

Usage:
    python3 build-data.py          # normal run
    python3 build-data.py --dry    # report what would change, write nothing
    python3 build-data.py --quiet  # only print warnings and errors
    python3 build-data.py --lists-only  # rebuild data/lists/ from data/states/ as they are

data/lists/<st>.json is the small copy of a state that pages download to draw a
list, a menu or a map popup (2026-12-28). It holds only the fields named in
build_list_record(), so a new field on a record never reaches it by accident.
assets/js/state-list.js reads it; test-state-lists.py checks it.

Safety:
  * Sanity checks run BEFORE writing. If any fail, nothing is written.
  * Per-state files are written atomically via a temp file + rename.
  * index.json is written atomically.
  * the master is rewritten only when meta needs updating.
"""
import json
import os
import sys
import datetime
from collections import Counter, defaultdict

from tier_classify import classify_office_tier

import scorecard_store

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
INDEX_PATH = os.path.join(DATA_DIR, 'index.json')
STATES_DIR = os.path.join(DATA_DIR, 'states')
LISTS_DIR = os.path.join(DATA_DIR, 'lists')

# Keys in scorecard.meta that should be copied into index.meta verbatim.
# total_candidates, last_updated, and states are recomputed by the splitter.
META_COPY_KEYS = [
    'title', 'version', 'description', 'methodology',
    'scoring_rules', 'survey', 'author',
]


def log(msg, quiet=False):
    if not quiet:
        print(msg)


def warn(msg):
    print(f"!! {msg}", file=sys.stderr)


def atomic_write(path, data, compact=False):
    """Write JSON to path via temp + rename so a crash mid-write can't
    leave the site serving half a file.

    compact=True produces a single-line, fully-minified JSON file (no spaces
    after separators) — used for the per-state data/states/*.json files to
    minimize browser download size.
    compact=False (default) produces indent=2 with a trailing newline.
    The scorecard master is not written here: scorecard_store.save() writes it,
    indented, as one file per state, and keeps every file far below GitHub's
    size limit (2026-12-23).
    """
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        if compact:
            json.dump(data, f, separators=(',', ':'), ensure_ascii=False)
        else:
            # ensure_ascii=False: matches the repo's real convention — default
            # True would \uXXXX-escape every em dash/curly quote/accented name,
            # producing a diff across tens of thousands of unrelated lines on any
            # run that rewrites this file. Fixed live (SRC-1203-CONGRESS-HANDOVER
            # round 2) after it blew up a pilot diff from 15 lines to 117,584.
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write('\n')
    os.replace(tmp, path)


def group_candidates_by_state(candidates):
    """Return {state_code: [candidate, ...]} with state codes upper-cased.
    Skips candidates with missing/empty state — those are ignored and
    reported as a warning."""
    by_state = defaultdict(list)
    missing = 0
    for c in candidates:
        st = (c.get('state') or '').strip().upper()
        if not st:
            missing += 1
            continue
        by_state[st].append(c)
    if missing:
        warn(f"{missing} candidates skipped (no state field)")
    return dict(by_state)


def check_duplicates(by_state):
    """Return [(state, slug, count), ...] for duplicate slugs within a state."""
    dupes = []
    for st, members in by_state.items():
        slug_counts = Counter(c.get('slug', '') for c in members if c.get('slug'))
        for slug, n in slug_counts.items():
            if n > 1:
                dupes.append((st, slug, n))
    return dupes


def sanity_check_pre_write(scorecard, by_state):
    """Return a list of error strings. Empty list = safe to write."""
    errors = []

    # 1. total_candidates in scorecard meta matches candidates array length
    actual = len(scorecard['candidates'])
    meta_total = scorecard['meta'].get('total_candidates')
    if meta_total is not None and meta_total != actual:
        # This is something we WILL fix, not an error — just note it.
        pass

    # 2. Duplicate slugs within a state — warning only. These represent real
    # people who share a name, or genuine data dupes. Either way the splitter
    # shouldn't block on them; they're reported so a later cleanup pass can
    # address them. Note: profile HTML files for dupes will collide at
    # candidates/{st}/{slug}.html and one will win.
    dupes = check_duplicates(by_state)
    if dupes:
        warn(f"{len(dupes)} duplicate slug(s) detected (profile files will collide):")
        for st, slug, n in dupes[:10]:
            warn(f"  {st}: '{slug}' appears {n} times")
        if len(dupes) > 10:
            warn(f"  ...and {len(dupes)-10} more")

    # 3. Sum of per-state counts equals total — blocking
    state_sum = sum(len(v) for v in by_state.values())
    if state_sum != actual:
        # Difference is candidates with missing state — warned already but
        # we should note the gap explicitly.
        diff = actual - state_sum
        if diff > 0:
            # Missing state candidates are warned, not fatal.
            pass
        else:
            errors.append(
                f"per-state sum ({state_sum}) > total candidates ({actual}) — "
                "this should never happen, refusing to write"
            )

    # 4. Categories present in scorecard — profile generator and index need them
    if not scorecard.get('categories'):
        errors.append("scorecard.json is missing 'categories' — refusing to write")

    return errors


def build_state_file(state_code, candidates):
    """Return the public state payload with one precomputed office tier.

    The master record's explicit ``office_tier`` override wins inside
    ``classify_office_tier``.  Writing the resolved value here lets browser
    pages consume the Python build's decision instead of maintaining a second
    JavaScript classifier.
    """
    public_candidates = []
    for candidate in candidates:
        built = dict(candidate)
        built['office_tier'] = classify_office_tier(candidate)
        public_candidates.append(built)
    return {
        'meta': {
            'state': state_code,
            'count': len(candidates),
        },
        'candidates': public_candidates,
    }


LIST_FORMAT = 1  # raise with FORMAT in assets/js/state-list.js when the shape changes


def _answered(answers, i):
    return i < len(answers) and (answers[i] is True or answers[i] is False)


def _is_index(q):
    return isinstance(q, int) and not isinstance(q, bool) and q >= 0


def _evidence_counts(c):
    """(backed, own): how many answered questions carry a citation, and how many
    of those rest on the official's own record. Same rules as backedAnswerCount()
    and ownRecordCount() in find-my-reps.html; test-state-lists.py runs both."""
    scores = c.get('scores') or {}
    backed, own = set(), set()
    for cat, per_question in (c.get('answer_footnotes') or {}).items():
        for i, refs in enumerate(per_question or []):
            if refs and _answered(scores.get(cat) or [], i):
                backed.add((cat, i))
    for claim in c.get('claims') or []:
        cat, i = claim.get('category'), claim.get('question_idx')
        if cat is None or not _is_index(i) or not _answered(scores.get(cat) or [], i):
            continue
        backed.add((cat, i))
        if claim.get('kind') not in ('party_platform', 'inferred'):
            own.add((cat, i))
    return len(backed), len(own)


def build_list_record(c, state_code, category_ids):
    """One official, cut down to what the list pages, the profile menu and the
    maps show. An allowlist: staff-only fields such as `notes` have no way in.
    Empty values are left out."""
    profile = c.get('profile') or {}
    candidacy = profile.get('candidacy') or {}
    scores = c.get('scores') or {}
    mark = {True: '1', False: '0', None: '-'}  # any other answer ("N/A") is 'n'
    out = {k: c.get(k) for k in ('slug', 'name', 'office', 'jurisdiction', 'level',
                                 'party', 'status', 'district', 'office_tier', 'photo')}
    if c.get('state') != state_code:
        out['state'] = c.get('state')
    # Answers, one character each, categories in meta.categories order, '.' between.
    out['scores'] = '.'.join(
        ''.join('n' if isinstance(a, str) else mark[a] for a in scores.get(cat) or [])
        for cat in category_ids).rstrip('.')
    out['adj'] = sum((v or {}).get('delta') or 0 for v in (profile.get('score_adjustments') or {}).values())
    out['backed_count'], out['own_count'] = _evidence_counts(c)
    out['claim_count'] = len(c.get('claims') or [])
    out['race_id'] = candidacy.get('race_id')
    out['incumbent'] = 1 if candidacy.get('is_incumbent') else 0
    church = c.get('church_affiliation') or {}
    if church.get('name') or church.get('denomination'):
        out['church'] = {k: church[k] for k in ('name', 'denomination', 'verified') if church.get(k)}
    # petition.html writes to U.S. senators, House members and governors only.
    if c.get('level') == 'federal' or 'governor' in (c.get('office') or '').lower():
        out['contact'] = profile.get('contact_form') or c.get('website')
        out['phone'] = profile.get('phone')
    return {k: v for k, v in out.items()
            if v is not None and v != '' and (v != 0 or k == 'district')}


def build_list_file(state_code, public_candidates, category_ids):
    return {
        'meta': {'format': LIST_FORMAT, 'state': state_code,
                 'count': len(public_candidates), 'categories': category_ids},
        'candidates': [build_list_record(c, state_code, category_ids) for c in public_candidates],
    }


def write_lists_from_states():
    """--lists-only: data/lists/ from data/states/ as they stand, nothing else touched."""
    with open(INDEX_PATH, encoding='utf-8') as f:
        category_ids = [cat['id'] for cat in json.load(f)['categories']]
    os.makedirs(LISTS_DIR, exist_ok=True)
    names = sorted(fn for fn in os.listdir(STATES_DIR) if fn.endswith('.json'))
    for fn in names:
        with open(os.path.join(STATES_DIR, fn), encoding='utf-8') as f:
            state = json.load(f)
        atomic_write(os.path.join(LISTS_DIR, fn),
                     build_list_file(state['meta']['state'], state['candidates'], category_ids), compact=True)
    remove_stale(LISTS_DIR, {fn[:-5] for fn in names})
    return len(names)


def remove_stale(folder, codes, dry=False):
    """Delete <code>.json files in folder for states that no longer exist."""
    removed = []
    for fn in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if fn.endswith('.json') and fn[:-5] not in codes:
            removed.append(fn)
            if not dry:
                os.remove(os.path.join(folder, fn))
    return removed


def _today_et():
    """Today's date in America/New_York, the site's home time zone.

    Was the UTC date (2026-06-01) so local and cloud builders agreed; an explicit
    zone keeps that agreement on any machine, and stops the evening build from
    stamping "data updated" / "Last verified" one day ahead (2026-12-05).
    """
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo('America/New_York')).date().isoformat()
    except Exception:  # no tz database on this machine: fixed Eastern offset
        return (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=5)).date().isoformat()


def build_index(scorecard, by_state, state_file_sizes):
    """Construct the new index.json structure. State list excludes orphans
    like '_metadata' by sourcing only from actual candidates."""
    today = _today_et()  # one fixed zone for every builder (no ping-pong), and the date readers see
    state_codes = sorted(by_state.keys())

    meta = {}
    for k in META_COPY_KEYS:
        if k in scorecard['meta']:
            meta[k] = scorecard['meta'][k]
    meta['total_candidates'] = sum(len(v) for v in by_state.values())
    meta['last_updated'] = today
    meta['states'] = state_codes

    states_block = {}
    for code in state_codes:
        members = by_state[code]
        fname = f"states/{code.lower()}.json"
        size_bytes = state_file_sizes.get(code, 0)
        states_block[code] = {
            'count': len(members),
            'file': fname,
            'size_kb': max(1, round(size_bytes / 1024)),
        }

    return {
        'meta': meta,
        'categories': scorecard.get('categories', []),
        'states': states_block,
    }


def prune_scorecard_meta(scorecard, by_state):
    """Prune stale entries from scorecard.meta.states (e.g. '_metadata' orphan)
    and refresh total_candidates + last_updated. Returns True if anything
    was changed."""
    changed = False
    today = _today_et()  # one fixed zone for every builder (no ping-pong), and the date readers see

    actual_states = sorted(by_state.keys())
    existing_states = scorecard['meta'].get('states', [])
    if existing_states != actual_states:
        scorecard['meta']['states'] = actual_states
        changed = True

    actual_total = sum(len(v) for v in by_state.values())
    if scorecard['meta'].get('total_candidates') != actual_total:
        scorecard['meta']['total_candidates'] = actual_total
        changed = True

    if scorecard['meta'].get('last_updated') != today:
        scorecard['meta']['last_updated'] = today
        changed = True

    return changed


def main():
    args = sys.argv[1:]
    dry = '--dry' in args or '--dry-run' in args
    quiet = '--quiet' in args

    if '--lists-only' in args:
        log(f"Wrote {write_lists_from_states()} data/lists/ file(s) from data/states/", quiet)
        return 0

    log("Reading the scorecard master", quiet)
    scorecard = scorecard_store.load()

    candidates = scorecard.get('candidates', [])
    log(f"  {len(candidates)} candidates in master", quiet)

    by_state = group_candidates_by_state(candidates)
    log(f"  {len(by_state)} distinct states", quiet)

    errors = sanity_check_pre_write(scorecard, by_state)
    if errors:
        warn("Sanity checks failed — NOT writing:")
        for e in errors:
            warn(f"  - {e}")
        return 1

    # Ensure states + lists dirs exist
    os.makedirs(STATES_DIR, exist_ok=True)
    os.makedirs(LISTS_DIR, exist_ok=True)
    category_ids = [cat['id'] for cat in scorecard['categories']]

    # ---- Write per-state files ----
    state_file_sizes = {}
    written = 0
    for state_code in sorted(by_state.keys()):
        members = by_state[state_code]
        state_data = build_state_file(state_code, members)
        fpath = os.path.join(STATES_DIR, f"{state_code.lower()}.json")
        if dry:
            # measure what the file would be (matches the compact write below)
            raw = json.dumps(state_data, separators=(',', ':'))
            state_file_sizes[state_code] = len(raw)
            continue
        atomic_write(fpath, state_data, compact=True)
        atomic_write(os.path.join(LISTS_DIR, f"{state_code.lower()}.json"),
                     build_list_file(state_code, state_data['candidates'], category_ids), compact=True)
        state_file_sizes[state_code] = os.path.getsize(fpath)
        written += 1

    # ---- Build + write index.json ----
    index = build_index(scorecard, by_state, state_file_sizes)
    if not dry:
        atomic_write(INDEX_PATH, index)

    # ---- Prune + optionally rewrite scorecard meta ----
    scorecard_changed = prune_scorecard_meta(scorecard, by_state)
    if scorecard_changed and not dry:
        scorecard_store.save(scorecard)

    # ---- Remove stale per-state files for states that no longer exist ----
    actual_lowers = {s.lower() for s in by_state.keys()}
    removed = remove_stale(STATES_DIR, actual_lowers, dry)
    remove_stale(LISTS_DIR, actual_lowers, dry)

    # ---- Summary ----
    if dry:
        log("DRY RUN — no files written", quiet)
    log(
        f"Wrote {written} per-state file(s) and their data/lists/ copies, "
        f"index.json, "
        f"{'scorecard.json (meta refreshed)' if scorecard_changed else 'scorecard.json unchanged'}",
        quiet,
    )
    if removed:
        log(f"Removed stale per-state files: {', '.join(removed)}", quiet)
    log(
        f"Total: {sum(len(v) for v in by_state.values())} candidates "
        f"across {len(by_state)} states",
        quiet,
    )
    return 0


if __name__ == '__main__':
    sys.exit(main())
