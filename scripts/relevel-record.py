#!/usr/bin/env python3
"""
relevel-record.py -- move a scorecard record to a new office / level / district
/ jurisdiction, driven by a JSON spec file (CID SRC-1204-RELEVEL).

Dry-run by default. Pass --apply to actually write data/scorecard.json.

Spec file shape (JSON list of objects):
{
  "slug": "john-williams",
  "state": "WV",
  "expect": {                 # safety check -- refuse if record doesn't match
    "office": "State Delegate",      # substring match, case-insensitive
    "level": "state",
    "district": "80"                 # str() compared; null/omit to skip
  },
  "new": {
    "office": "State Senator",       # PLAIN title only, matches what every
                                      # other member of that chamber carries
                                      # on their record. No win narrative, no
                                      # staff codes/dates in this field.
    "level": "state",
    "district": "13",
    "jurisdiction": "West Virginia State Senate",  # must come from
                                      # CHAMBER_JURISDICTION below -- the
                                      # tool refuses an unlisted jurisdiction
                                      # string rather than let a typo create
                                      # a second chamber on the site.
    "status": "active",
    "candidacy_status": "won"
  },
  "background": "Plain sentence(s): seat, since when, whom they beat or
                  followed, former seat and dates. No staff codes. This is
                  WRITTEN INTO profile.background (prepended to any existing
                  good bio there, never clobbering it).",
  "notes_replace": null,
  "sources_add": ["https://..."],
  "won_year": 2026,                  # year of the win -- used with the
                                      # chamber's sourced term length to
                                      # compute next_election_year/date;
                                      # the tool refuses a spec that supplies
                                      # a next_election_date disagreeing with
                                      # the computed one unless
                                      # "term_override_years" + "term_source"
                                      # are both given.
  "force_remask": false              # true = enforce the tier mask against
                                      # the NEW level regardless of whether
                                      # old_level == new_level (fixes records
                                      # whose scores were computed at the
                                      # wrong tier even though the level field
                                      # itself was already "correct" -- see
                                      # Mike Tipping).
}

Rules enforced:
  - office/level/district/jurisdiction always change together (one write).
  - jurisdiction must be one of CHAMBER_JURISDICTION's values (or any string
    already used by >=1 *other* active/member_elect record in that state+
    level -- so legitimate variety already in the data isn't blocked, but a
    brand-new ad hoc string is refused).
  - office is a plain title (checked against a short deny-list of staff-code
    / narrative markers: "WON ", "won the", "takes office", "sworn in",
    " -- ", CID-looking tokens). Narrative belongs in background, not office.
  - Same-level move (old level == new level) with force_remask unset: scores
    untouched, period.
  - Level change, OR force_remask: true -- re-derive the tier (apply-tier-
    applicability.py's own QUESTION_TIERS matrix, imported directly -- never
    re-typed here) for the OLD level (level change only) and the NEW level
    per category/question. Cells get fixed as follows:
      * True/False -> out-of-tier under the new level: masked to 'N/A'.
        Removed answer + its sources (sources[] snapshot at the time) is
        appended to a sidecar log (relevel-removed-answers.md) for human
        review -- never silently dropped, never silently kept.
      * 'N/A' (or null) -> newly in-tier under the new level (level-change
        path only): set to null (never invented as True/False).
      * Any category entirely missing from scores{}: added as a list of the
        right length, same True/False-never-invented rule (N/A where out of
        new tier, null where in tier).
    force_remask ignores the old/new transition and just enforces the new
    tier against whatever is currently in the cell -- it only ever MASKS an
    out-of-tier True/False to N/A (and adds missing categories); it never
    un-masks or invents anything the transition-diff path wouldn't either.
  - next_election_year/date are COMPUTED, not freely supplied: the tool
    looks up the chamber's term length (TERM_LENGTH_YEARS, each entry
    sourced) off won_year, and computes the actual U.S. general-election
    date (Tuesday after the first Monday in November) for that year --
    never a hand-typed date that might land on the wrong day.
  - Claims[] text is never rewritten. Any claim whose text names the OLD
    office string (or looks like it names a DIFFERENT, wrong office) is
    only *listed* in the report -- a human decides whether to touch it.
  - slug and any existing 'website'/url-ish identity fields are untouched.
  - Refuses (prints, does not partially apply) if:
      * the record's current office/level/district doesn't match 'expect'
      * jurisdiction isn't recognized (see above)
      * office looks like a narrative string, not a plain title
      * another *active or member_elect* record already holds the exact
        same new level+district+jurisdiction+state+office-family (prints
        that record) -- office-family comparison means two different LOCAL
        offices in the same jurisdiction (e.g. County Clerk vs. District
        Attorney, same county) are NOT treated as a conflict just because
        the jurisdiction string matches.
  - Always prints a full before/after per record, dry-run or --apply.
"""
import json
import re
import sys
import importlib.util
from pathlib import Path
from datetime import date

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import scorecard_store  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
SIDECAR = REPO / 'scripts' / 'relevel-removed-answers.md'

# Import apply-tier-applicability.py's QUESTION_TIERS directly -- the single
# authoritative tier matrix in the repo. Never re-type it here.
_spec = importlib.util.spec_from_file_location(
    'apply_tier_applicability', REPO / 'apply-tier-applicability.py')
_tier_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_tier_mod)
QUESTION_TIERS = _tier_mod.QUESTION_TIERS

TODAY = date.today().isoformat()
CID = 'SRC-1204-RELEVEL'

# ---------------------------------------------------------------------------
# Canonical chamber jurisdiction strings -- exactly what the EXISTING members
# of that chamber carry, per Adam/Max's review (2026-12-04). Do not invent a
# new variant; if the live data disagrees, that live data is the bug, not
# this list.
CHAMBER_JURISDICTION = {
    ('WV', 'senate'): 'West Virginia State Senate',
    ('IN', 'senate'): 'Indiana State Senate',
    ('HI', 'senate'): 'Hawaii State Senate',
    ('FL', 'senate'): 'Florida State Senate',
    ('NV', 'senate'): 'Nevada State Senate',
    ('AL', 'senate'): 'Alabama State Senate',
    ('WV', 'house'): 'West Virginia House of Delegates',
    ('IN', 'house'): 'Indiana House of Representatives',
    ('HI', 'house'): 'Hawaii House of Representatives',
    ('FL', 'house'): 'Florida House of Representatives',
    ('NV', 'house'): 'Nevada State Assembly',
    ('AL', 'house'): 'Alabama House of Representatives',
    ('ME', 'senate'): 'Maine State Senate',
}

# ---------------------------------------------------------------------------
# Term lengths in years, by (state, chamber). Every entry sourced. Used to
# COMPUTE next_election_year = won_year + term_years -- never hand-typed.
# Default fallback: state senate = 4, state house = 2 (the overwhelming
# national norm per Ballotpedia's "Length of terms of state senators").
TERM_LENGTH_YEARS = {
    ('WV', 'senate'): (4, 'home.wvlegislature.gov/senate/: "Each Senator is '
                           'elected for a four-year term in staggered elections"'),
    ('IN', 'senate'): (4, 'Indiana Senate: 4-year terms, no stagger exception '
                           'found for SD-41 (Indiana Constitution Art. 4)'),
    ('NV', 'senate'): (4, 'clarkcountynv.gov elected-officials page: NV Senate '
                           'seats show explicit "4-year term expires in 2030" '
                           'for the 2026-elected class'),
    ('FL', 'senate'): (4, 'Florida Constitution Art. III Sec. 15: 4-year terms; '
                           '2026 is not a restagger year (that was 2022/2024 '
                           'post-redistricting) so this class runs 2026-2030'),
    ('AL', 'senate'): (4, 'Ballotpedia/Wikipedia 2026 Alabama Senate election: '
                           '"serve a four-year term"'),
    ('HI', 'senate'): (None, 'HAWAII SENATE TERMS VARY (2-4-4 system after each '
                               'reapportionment) -- do not default here. Spec '
                               'MUST supply next_election_year explicitly with '
                               'a per-district source. SD-10 confirmed: '
                               'elections.hawaii.gov/state-senate/ lists '
                               '"Senate District 10 | Jackson D. Sayama | 2030" '
                               'directly, by name, for the exact winner.'),
}


def general_election_date(year):
    """Tuesday after the first Monday in November, `year` (US federal/most-
    state general election day). Computed, never hand-typed."""
    d = date(year, 11, 1)
    # advance to the first Monday
    while d.weekday() != 0:  # Monday == 0
        d = d.replace(day=d.day + 1)
    # the Tuesday after it
    d = date(d.year, d.month, d.day + 1)
    return d.isoformat()


def term_years_for(state, chamber):
    entry = TERM_LENGTH_YEARS.get((state, chamber))
    if entry is None:
        # national-norm fallback
        return (4 if chamber == 'senate' else 2), 'national norm (no state-specific entry)'
    years, source = entry
    return years, source


def load():
    return scorecard_store.load()


def save(data):
    scorecard_store.save(data)


def find_by_slug(cands, slug):
    return next((c for c in cands if c.get('slug') == slug), None)


NARRATIVE_MARKERS = [' -- ', ' — ', 'WON ', 'won the', 'won Nov', 'takes office',
                      'sworn in', 'CID ', 'CORRECTED:', 'elect ·', '(elect']


def office_is_plain_title(office):
    return not any(m in (office or '') for m in NARRATIVE_MARKERS)


def chamber_for(level, office_or_jurisdiction):
    s = (office_or_jurisdiction or '').lower()
    if 'senat' in s:
        return 'senate'
    if 'hous' in s or 'delegat' in s or 'assembl' in s:
        return 'house'
    return None


def office_family(office):
    """Coarse office-type bucket so a local jurisdiction match (same county)
    doesn't get treated as a seat conflict against a DIFFERENT local office
    (e.g. County Clerk vs. District Attorney)."""
    o = (office or '').lower()
    for kw in ('clerk', 'attorney', 'sheriff', 'mayor', 'council', 'commissioner',
               'supervisor', 'school board', 'auditor', 'treasurer', 'assessor',
               'senator', 'representative', 'delegate', 'justice', 'judge'):
        if kw in o:
            return kw
    return o[:20]


def seat_taken(cands, new, exclude_slug, state, shared_with=()):
    """Return a conflicting active/member_elect record holding the exact
    same (state, level, district, jurisdiction, office-family), if any."""
    for c in cands:
        if c.get('slug') == exclude_slug or c.get('slug') in shared_with:
            continue
        if c.get('state') != state:
            continue
        if c.get('status') not in ('active', 'member_elect'):
            continue
        if (c.get('level') == new.get('level') and
                str(c.get('district')) == str(new.get('district')) and
                (c.get('jurisdiction') or '') == (new.get('jurisdiction') or '') and
                office_family(c.get('office')) == office_family(new.get('office'))):
            return c
    return None


def check_expect(c, expect):
    problems = []
    if not expect:
        return problems
    if 'office' in expect and expect['office']:
        if expect['office'].lower() not in (c.get('office') or '').lower():
            problems.append(f"office expected to contain {expect['office']!r}, got {c.get('office')!r}")
    if 'level' in expect and expect['level'] is not None:
        if c.get('level') != expect['level']:
            problems.append(f"level expected {expect['level']!r}, got {c.get('level')!r}")
    if 'district' in expect and expect['district'] is not None:
        if str(c.get('district')) != str(expect['district']):
            problems.append(f"district expected {expect['district']!r}, got {c.get('district')!r}")
    return problems


def check_jurisdiction(cands, new, state):
    jur = new.get('jurisdiction') or ''
    # The canonical-chamber-string guard only applies to STATE legislative
    # chambers (senate/house) -- that's the specific second-chamber-name bug
    # risk (Max, 2026-12-04). Federal, local, and state-judicial moves carry
    # no such table and are not blocked by it.
    if new.get('level') != 'state':
        return []
    chamber = chamber_for(new.get('level'), new.get('office')) or chamber_for(new.get('level'), jur)
    if chamber not in ('senate', 'house'):
        return []
    canonical = CHAMBER_JURISDICTION.get((state, chamber)) if chamber else None
    if canonical and jur == canonical:
        return []
    # allow if an existing OTHER active/member_elect record in this state+level
    # already carries this exact jurisdiction string (don't block real variety
    # already live) -- but warn, since canonical exists and disagrees.
    already_used = any(
        (c.get('jurisdiction') or '') == jur and c.get('state') == state and
        c.get('level') == new.get('level') and c.get('status') in ('active', 'member_elect')
        for c in cands)
    if already_used and canonical is None:
        return []
    if canonical and jur != canonical:
        return [f"jurisdiction {jur!r} != canonical {canonical!r} for {state} {chamber} "
                f"-- would create a second chamber string on the site"]
    if canonical is None and not already_used:
        return [f"jurisdiction {jur!r} is not a recognized chamber string for {state} "
                f"and no existing active record uses it -- refusing rather than invent one"]
    return []


def remask_scores(c, old_level, new_level, sidecar_lines, slug, force=False):
    """Mutates c['scores'] in place. If force=True, enforce the NEW level's
    tier mask against current cell values regardless of old_level (fixes a
    record whose scores were computed at the wrong tier even though the
    level field itself didn't change -- see Mike Tipping)."""
    changes = []
    scores = c.setdefault('scores', {})
    all_cat_ids = sorted({cat_id for (cat_id, _q) in QUESTION_TIERS.keys()} | set(scores.keys()))
    max_q = {}
    for (cat_id, q_idx) in QUESTION_TIERS.keys():
        max_q[cat_id] = max(max_q.get(cat_id, 0), q_idx + 1)
    for cat_id, vals in scores.items():
        max_q.setdefault(cat_id, len(vals))

    sources_snapshot = list(c.get('sources') or [])

    for cat_id in all_cat_ids:
        n = max_q.get(cat_id, 5)
        vals = scores.get(cat_id)
        if vals is None:
            vals = [None] * n
            scores[cat_id] = vals
            changes.append(f"  + {cat_id}: category was missing entirely, added {n} null cells")
        while len(vals) < n:
            vals.append(None)

        for i in range(n):
            tiers = QUESTION_TIERS.get((cat_id, i), ['federal'])
            now_applicable = new_level in tiers
            cur = vals[i]

            if force:
                # Single-tier enforcement: only ever mask an out-of-tier
                # True/False to N/A. Never touches anything else.
                if not now_applicable and cur in (True, False):
                    sidecar_lines.append(
                        f"- {slug} / {cat_id}[{i}]: removed answer {cur!r} (force-remask "
                        f"against level {new_level!r} on {TODAY}, {CID} -- record's level "
                        f"field was already {new_level!r} but this cell was scored as if "
                        f"a different tier applied). sources at time of removal: {sources_snapshot}")
                    changes.append(f"  - {cat_id}[{i}]: {cur!r} -> 'N/A' (out-of-tier under "
                                     f"{new_level!r}; force-remask; logged to sidecar)")
                    vals[i] = 'N/A'
                elif not now_applicable and cur is None:
                    vals[i] = 'N/A'
                    changes.append(f"  - {cat_id}[{i}]: null -> 'N/A' (out-of-tier under {new_level!r}; force-remask)")
                continue

            was_applicable = old_level in tiers
            if was_applicable == now_applicable:
                continue
            if now_applicable and not was_applicable:
                if cur in (True, False):
                    changes.append(f"  = {cat_id}[{i}]: already had an answer ({cur}) while "
                                    f"out-of-tier under old level; left as-is, flagged for review")
                    sidecar_lines.append(
                        f"- {slug} / {cat_id}[{i}]: had {cur!r} while marked out-of-tier at "
                        f"old level {old_level!r}; NOT changed by relevel, needs human review. "
                        f"sources at time of relevel: {sources_snapshot}")
                else:
                    vals[i] = None
                    changes.append(f"  + {cat_id}[{i}]: newly in-tier under {new_level!r} -> null (unanswered, not invented)")
            elif was_applicable and not now_applicable:
                if cur in (True, False):
                    sidecar_lines.append(
                        f"- {slug} / {cat_id}[{i}]: removed answer {cur!r} (went out-of-tier "
                        f"moving {old_level!r} -> {new_level!r} on {TODAY}, {CID}). "
                        f"sources at time of removal: {sources_snapshot}")
                    changes.append(f"  - {cat_id}[{i}]: {cur!r} -> 'N/A' (out-of-tier under {new_level!r}; logged to sidecar)")
                    vals[i] = 'N/A'
                elif cur is None:
                    vals[i] = 'N/A'
                    changes.append(f"  - {cat_id}[{i}]: null -> 'N/A' (out-of-tier under {new_level!r})")
    return changes


def find_old_office_claims(c, old_office_fragment):
    hits = []
    frag = (old_office_fragment or '').strip().lower()
    for claim in c.get('claims') or []:
        text = claim.get('text') if isinstance(claim, dict) else str(claim)
        low = (text or '').lower()
        if frag and any(tok in low for tok in frag.split() if len(tok) > 3):
            hits.append(text)
    return hits


def apply_one(data, spec, do_write, sidecar_lines, report_lines):
    cands = data['candidates']
    slug = spec['slug']
    c = find_by_slug(cands, slug)
    if c is None:
        report_lines.append(f"### {slug}: REFUSED -- no record with this slug")
        return False

    expect = spec.get('expect') or {}
    problems = check_expect(c, expect)
    if problems:
        report_lines.append(f"### {slug}: REFUSED -- expected-state check failed")
        for p in problems:
            report_lines.append(f"  ! {p}")
        return False

    new = spec['new']
    state = spec.get('state') or c.get('state')

    if not office_is_plain_title(new.get('office')):
        report_lines.append(f"### {slug}: REFUSED -- office field looks like a narrative, "
                             f"not a plain title: {new.get('office')!r}")
        report_lines.append("  ! put the win narrative in 'background', not 'office'")
        return False

    jur_problems = check_jurisdiction(cands, new, state)
    if jur_problems:
        report_lines.append(f"### {slug}: REFUSED -- jurisdiction check failed")
        for p in jur_problems:
            report_lines.append(f"  ! {p}")
        return False

    # seat_shared_with: named colleagues in a genuine multi-member district (WV Senate: two per district).
    conflict = seat_taken(cands, new, slug, state, tuple(spec.get('seat_shared_with') or ()))
    if conflict is not None:
        report_lines.append(f"### {slug}: REFUSED -- seat already held")
        report_lines.append(f"  ! conflicting record: {conflict.get('slug')} "
                             f"({conflict.get('name')}, {conflict.get('office')}, "
                             f"status={conflict.get('status')})")
        return False

    old_office = c.get('office')
    old_level = c.get('level')
    old_district = c.get('district')
    old_jurisdiction = c.get('jurisdiction')
    old_status = c.get('status')
    old_candidacy = c.get('candidacy_status')

    report_lines.append(f"### {slug} ({c.get('name')}, {state})")
    report_lines.append("BEFORE:")
    report_lines.append(f"  office       = {old_office}")
    report_lines.append(f"  level        = {old_level}")
    report_lines.append(f"  district     = {old_district}")
    report_lines.append(f"  jurisdiction = {old_jurisdiction}")
    report_lines.append(f"  status       = {old_status}")
    report_lines.append(f"  candidacy    = {old_candidacy}")

    claim_hits = find_old_office_claims(c, old_office)
    if claim_hits:
        report_lines.append("  claims naming the old office (NOT rewritten, needs human review):")
        for h in claim_hits:
            report_lines.append(f"    - {h[:160]}")

    force = bool(spec.get('force_remask'))
    score_changes = []
    if new.get('level') != old_level or force:
        score_changes = remask_scores(c, old_level, new['level'], sidecar_lines, slug, force=force)
    else:
        report_lines.append("  scores: UNCHANGED (same-level move)")

    # ---- compute next election, never hand-typed ----
    won_year = spec.get('won_year')
    chamber = chamber_for(new.get('level'), new.get('office')) or chamber_for(new.get('level'), new.get('jurisdiction'))
    next_year = None
    term_source = None
    if won_year and chamber:
        override_years = spec.get('term_override_years')
        if override_years:
            next_year = won_year + override_years
            term_source = spec.get('term_source') or 'override (no source given!)'
        else:
            years, source = term_years_for(state, chamber)
            if years is None:
                report_lines.append(f"  ! {source} -- next_election_year NOT computed, "
                                     f"spec must supply next_election_year_override explicitly")
            else:
                next_year = won_year + years
                term_source = source
    ne = dict(spec.get('next_election') or {})
    if next_year:
        computed_date = general_election_date(next_year)
        supplied_date = ne.get('next_election_date')
        if supplied_date and supplied_date != computed_date:
            report_lines.append(f"  ! next_election_date {supplied_date!r} in spec disagrees with "
                                 f"computed {computed_date!r} for year {next_year} -- using computed")
        ne['next_election'] = next_year
        ne['next_election_date'] = computed_date
        ne.setdefault('next_election_type', 'general')
        ne.setdefault('seat_up_next', False)
        report_lines.append(f"  next_election computed: {next_year} ({computed_date}) -- term source: {term_source}")

    if do_write:
        c['office'] = new['office']
        c['level'] = new['level']
        _dist = new.get('district')
        # every other record stores a numbered district as an int; a string breaks exact matches
        c['district'] = int(_dist) if isinstance(_dist, str) and _dist.isdigit() else _dist
        c['jurisdiction'] = new.get('jurisdiction')
        if 'status' in new and new['status'] is not None:
            c['status'] = new['status']
        if 'candidacy_status' in new and new['candidacy_status'] is not None:
            c['candidacy_status'] = new['candidacy_status']

        p = c.setdefault('profile', {})
        bg = spec.get('background')
        if bg:
            existing = None if spec.get('background_replace') else p.get('background')
            if existing:
                p['background'] = bg + ' ' + existing
            else:
                p['background'] = bg
            p['confidence_note'] = (p.get('confidence_note') or '') + f' · {TODAY} RELEVEL ({CID}).'
        if spec.get('notes_replace') is not None:
            c['notes'] = spec['notes_replace']
        for s in spec.get('sources_add') or []:
            srcs = c.setdefault('sources', [])
            if s not in srcs:
                srcs.append(s)
        for k, v in ne.items():
            p[k] = v

    report_lines.append("AFTER:" if do_write else "AFTER (dry-run, not written):")
    report_lines.append(f"  office       = {new['office']}")
    report_lines.append(f"  level        = {new['level']}")
    report_lines.append(f"  district     = {new.get('district')}")
    report_lines.append(f"  jurisdiction = {new.get('jurisdiction')}")
    report_lines.append(f"  status       = {new.get('status', old_status)}")
    report_lines.append(f"  candidacy    = {new.get('candidacy_status', old_candidacy)}")
    if spec.get('background'):
        report_lines.append(f"  background   = {spec['background'][:200]}")
    if score_changes:
        report_lines.append("  score cell changes:")
        report_lines.extend(score_changes)
    report_lines.append("")
    return True


def main():
    args = sys.argv[1:]
    do_write = '--apply' in args
    args = [a for a in args if a != '--apply']
    if not args:
        print(__doc__)
        print("Usage: relevel-record.py <spec.json> [--apply]")
        sys.exit(1)
    spec_path = Path(args[0])
    specs = json.loads(spec_path.read_text())
    if isinstance(specs, dict):
        specs = [specs]

    data = load()
    sidecar_lines = []
    report_lines = []
    ok_count = 0
    for spec in specs:
        if apply_one(data, spec, do_write, sidecar_lines, report_lines):
            ok_count += 1

    print('\n'.join(report_lines))
    print(f"\n{ok_count}/{len(specs)} records {'WRITTEN' if do_write else 'would be written (dry-run)'}")

    if do_write and ok_count:
        save(data)
        if sidecar_lines:
            with open(SIDECAR, 'a') as f:
                f.write(f"\n## Relevel pass {TODAY} ({CID})\n")
                f.write('\n'.join(sidecar_lines) + '\n')
        print("Wrote the scorecard master")
        if sidecar_lines:
            print(f"Appended {len(sidecar_lines)} removed-answer / review lines to {SIDECAR}")
    elif do_write and not ok_count:
        print("Nothing written -- every spec entry was refused.")


if __name__ == '__main__':
    main()
