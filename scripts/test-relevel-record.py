#!/usr/bin/env python3
"""
test-relevel-record.py -- unit tests for relevel-record.py (SRC-1204-RELEVEL).

Runs entirely against small made-up fixtures in a throwaway temp directory --
never touches the live repo's data/scorecard.json, so results never depend on
live data or change when the live data changes.

Usage: python3 scripts/test-relevel-record.py
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TOOL_SRC = REPO / 'scripts' / 'relevel-record.py'
TIER_SRC = REPO / 'apply-tier-applicability.py'

passed = 0
failed = 0


def check(name, cond):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS: {name}")
    else:
        failed += 1
        print(f"FAIL: {name}")


FIXTURE_CANDIDATES = [
    {
        'slug': 'test-delegate', 'name': 'Test Delegate', 'state': 'ZZ',
        'level': 'state', 'district': '80', 'office': 'State Delegate',
        'jurisdiction': 'Zetaland House of Delegates', 'status': 'active',
        'candidacy_status': 'incumbent_seeking_reelection',
        'claims': [{'text': 'Voted no on the Zetaland Delegate budget bill.'}],
        'sources': ['https://example.test/delegate'],
        'profile': {'background': 'Existing good bio paragraph.'},
        'scores': {
            # border_immigration[0] (physical border barrier) is federal+state
            # only per the real QUESTION_TIERS matrix -- NOT local. A state->
            # local move must mask this one; sanctity_of_life[0] is universal
            # (federal+state+local) so it must NOT be touched by the same move.
            'border_immigration': [True, None, None, None, None],
            'sanctity_of_life': [False, None, None, None, None],
            'foreign_policy_restraint': [None, None, None, None, None],
        },
    },
    {
        'slug': 'test-senator-free-seat', 'name': 'Nobody Yet', 'state': 'ZZ',
        'level': 'state', 'district': '999', 'office': 'State Senator',
        'jurisdiction': 'NOTAREALCHAMBER', 'status': 'former',
    },
    {
        'slug': 'test-conflict-holder', 'name': 'Test Holder', 'state': 'ZZ',
        'level': 'state', 'district': '13', 'office': 'State Senator',
        'jurisdiction': 'Zetaland State Senate', 'status': 'active',
    },
    {
        'slug': 'test-local-clerk', 'name': 'Local Clerk', 'state': 'ZZ',
        'level': 'local', 'district': None, 'office': 'County Clerk',
        'jurisdiction': 'Zeta County, Zetaland', 'status': 'active',
    },
    {
        'slug': 'test-mover-to-clerk', 'name': 'Mover To Clerk', 'state': 'ZZ',
        'level': 'state', 'district': '50', 'office': 'State Delegate',
        'jurisdiction': 'Zetaland House of Delegates', 'status': 'active',
        'candidacy_status': 'incumbent_seeking_reelection', 'scores': {},
    },
    {
        'slug': 'test-mistiered', 'name': 'Mistiered Senator', 'state': 'ZZ',
        'level': 'state', 'district': '8', 'office': 'State Senator',
        'jurisdiction': 'Zetaland State Senate', 'status': 'active',
        'scores': {
            # economic_stewardship[1] is federal-only in the real matrix;
            # this record wrongly carries a real answer there even though
            # level is already 'state'.
            'economic_stewardship': [None, False, None, None, None],
            'foreign_policy_restraint': [None, True, None, None, None],
        },
    },
]


class Harness:
    def __init__(self):
        self.tmpdir = Path(tempfile.mkdtemp(prefix='relevel-test-'))
        (self.tmpdir / 'scripts').mkdir()
        (self.tmpdir / 'data').mkdir()
        shutil.copy(TOOL_SRC, self.tmpdir / 'scripts' / 'relevel-record.py')
        shutil.copy(TIER_SRC, self.tmpdir / 'apply-tier-applicability.py')
        for helper in ('scorecard_store.py', 'tier_classify.py'):   # both are imported by the two above
            shutil.copy(REPO / helper, self.tmpdir / helper)
        self.scorecard = self.tmpdir / 'data' / 'scorecard.json'
        self.reset()

    def reset(self):
        self.scorecard.write_text(json.dumps({'candidates': [dict(c) for c in FIXTURE_CANDIDATES]}))

    def run_tool(self, spec_obj, apply=False):
        spec_path = self.tmpdir / 'scripts' / '_spec.json'
        spec_path.write_text(json.dumps(spec_obj))
        cmd = ['python3', str(self.tmpdir / 'scripts' / 'relevel-record.py'), str(spec_path)]
        if apply:
            cmd.append('--apply')
        r = subprocess.run(cmd, cwd=self.tmpdir, capture_output=True, text=True)
        spec_path.unlink()
        return r

    def load_candidate(self, slug):
        data = json.loads(self.scorecard.read_text())
        return next(c for c in data['candidates'] if c['slug'] == slug)

    def cleanup(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)


def test_same_level_dry_run(h):
    h.reset()
    r = h.run_tool([{
        "slug": "test-delegate", "state": "ZZ",
        "expect": {"office": "State Delegate", "level": "state", "district": "80"},
        "new": {"office": "State Senator", "level": "state", "district": "20",
                "jurisdiction": "Zetaland State Senate"},
        "background": "Won the Zetaland Senate District 20 seat Nov 3, 2026, defeating no one in particular.",
        "won_year": 2026,
    }], apply=False)
    check("same-level dry-run exits 0", r.returncode == 0)
    check("same-level dry-run reports UNCHANGED scores", "UNCHANGED (same-level move)" in r.stdout)
    before = h.load_candidate('test-delegate')
    check("same-level dry-run did not touch district", before['district'] == '80')


def test_expect_mismatch_refuses(h):
    h.reset()
    r = h.run_tool([{
        "slug": "test-delegate", "state": "ZZ",
        "expect": {"office": "Totally Wrong Office String", "level": "state", "district": "999"},
        "new": {"office": "State Senator", "level": "state", "district": "1",
                "jurisdiction": "Zetaland State Senate"},
    }], apply=True)
    check("expect mismatch refuses", "REFUSED" in r.stdout)
    check("expect mismatch writes nothing", "0/1" in r.stdout)
    after = h.load_candidate('test-delegate')
    check("record unchanged after refused run", after['office'] == 'State Delegate')


def test_seat_conflict_refuses(h):
    h.reset()
    r = h.run_tool([{
        "slug": "test-delegate", "state": "ZZ",
        "expect": {"level": "state", "district": "80"},
        "new": {"office": "State Senator", "level": "state", "district": "13",
                "jurisdiction": "Zetaland State Senate"},
    }], apply=True)
    check("seat conflict refuses", "REFUSED -- seat already held" in r.stdout)
    check("seat conflict names the holder", "test-conflict-holder" in r.stdout)


def test_local_office_family_not_falsely_blocked(h):
    h.reset()
    # Same jurisdiction as test-local-clerk, but a DIFFERENT office (District
    # Attorney, not Clerk) -- must NOT be refused as a seat conflict.
    r = h.run_tool([{
        "slug": "test-mover-to-clerk", "state": "ZZ",
        "expect": {"level": "state", "district": "50"},
        "new": {"office": "District Attorney", "level": "local", "district": None,
                "jurisdiction": "Zeta County, Zetaland"},
    }], apply=True)
    check("different local office in same jurisdiction is NOT a conflict", "REFUSED" not in r.stdout)
    check("different local office move applied", "1/1" in r.stdout)


def test_local_office_family_blocked_when_same(h):
    h.reset()
    r = h.run_tool([{
        "slug": "test-mover-to-clerk", "state": "ZZ",
        "expect": {"level": "state", "district": "50"},
        "new": {"office": "County Clerk", "level": "local", "district": None,
                "jurisdiction": "Zeta County, Zetaland"},
    }], apply=True)
    check("same local office family in same jurisdiction IS a conflict", "REFUSED -- seat already held" in r.stdout)
    check("conflict names the clerk holder", "test-local-clerk" in r.stdout)


def test_office_narrative_refused(h):
    h.reset()
    r = h.run_tool([{
        "slug": "test-delegate", "state": "ZZ",
        "expect": {"level": "state", "district": "80"},
        "new": {"office": "State Senator -- WON Nov 3, 2026 general", "level": "state",
                "district": "13", "jurisdiction": "Zetaland State Senate"},
    }], apply=True)
    check("narrative office string refused", "looks like a narrative" in r.stdout)
    check("narrative office nothing written", "0/1" in r.stdout)


def test_unrecognized_jurisdiction_refused(h):
    h.reset()
    r = h.run_tool([{
        "slug": "test-delegate", "state": "ZZ",
        "expect": {"level": "state", "district": "80"},
        "new": {"office": "State Senator", "level": "state", "district": "13",
                "jurisdiction": "Zetaland Senate (made up string)"},
    }], apply=True)
    check("unrecognized jurisdiction refused", "jurisdiction check failed" in r.stdout)


def test_background_prepended_not_clobbered(h):
    h.reset()
    r = h.run_tool([{
        "slug": "test-delegate", "state": "ZZ",
        "expect": {"level": "state", "district": "80"},
        "new": {"office": "State Senator", "level": "state", "district": "20",
                "jurisdiction": "Zetaland State Senate"},
        "background": "Won Senate District 20 Nov 3, 2026.",
    }], apply=True)
    after = h.load_candidate('test-delegate')
    bg = after.get('profile', {}).get('background', '')
    check("background prepended", bg.startswith('Won Senate District 20'))
    check("existing bio preserved", 'Existing good bio paragraph.' in bg)


def test_next_election_computed_correctly(h):
    h.reset()
    r = h.run_tool([{
        "slug": "test-delegate", "state": "ZZ",
        "expect": {"level": "state", "district": "80"},
        "new": {"office": "State Senator", "level": "state", "district": "20",
                "jurisdiction": "Zetaland State Senate"},
        "won_year": 2026,
    }], apply=True)
    after = h.load_candidate('test-delegate')
    # ZZ isn't in TERM_LENGTH_YEARS -> national-norm fallback (senate = 4yr)
    # 2026 + 4 = 2030; Tuesday after first Monday in Nov 2030 = Nov 5, 2030.
    check("next_election year computed", after['profile'].get('next_election') == 2030)
    check("next_election date is the real election day, not a guess",
          after['profile'].get('next_election_date') == '2030-11-05')


def test_level_change_remasks_only_changed_cells(h):
    h.reset()
    r = h.run_tool([{
        "slug": "test-delegate", "state": "ZZ",
        "expect": {"level": "state", "district": "80"},
        "new": {"office": "U.S. Representative", "level": "federal",
                "district": "2", "jurisdiction": "United States House of Representatives"},
    }], apply=True)
    check("level-change run applied", "1/1" in r.stdout)
    after = h.load_candidate('test-delegate')
    check("level changed to federal", after['level'] == 'federal')
    fpr = after['scores']['foreign_policy_restraint']
    check("newly-in-tier cell is null, not invented True/False", fpr[0] in (None, 'N/A'))
    check("no invented True/False anywhere in remasked categories",
          all(v in (True, False, None, 'N/A') for cat in after['scores'].values() for v in cat))


def test_removed_answer_logged_to_sidecar(h):
    h.reset()
    sidecar = h.tmpdir / 'scripts' / 'relevel-removed-answers.md'
    if sidecar.exists():
        sidecar.unlink()
    r = h.run_tool([{
        "slug": "test-delegate", "state": "ZZ",
        "expect": {"level": "state", "district": "80"},
        "new": {"office": "City Council Member", "level": "local",
                "district": None, "jurisdiction": "Zeta City"},
    }], apply=True)
    after = h.load_candidate('test-delegate')
    check("out-of-tier True got masked to N/A", after['scores']['border_immigration'][0] == 'N/A')
    check("universal-tier cell untouched by the same move", after['scores']['sanctity_of_life'][0] is False)
    sidecar_text = sidecar.read_text() if sidecar.exists() else ''
    check("removed answer logged to sidecar", 'border_immigration[0]' in sidecar_text)


def test_force_remask_fixes_mistiered_record(h):
    h.reset()
    before = h.load_candidate('test-mistiered')
    check("fixture has an out-of-tier answer before the run",
          before['scores']['economic_stewardship'][1] is False)
    r = h.run_tool([{
        "slug": "test-mistiered", "state": "ZZ",
        "expect": {"level": "state", "office": "State Senator"},
        "new": {"office": "State Senator", "level": "state", "district": "8",
                "jurisdiction": "Zetaland State Senate"},
        "force_remask": True,
    }], apply=True)
    check("force-remask run applied", "1/1" in r.stdout)
    after = h.load_candidate('test-mistiered')
    check("force-remask masked the federal-only cell even though level field didn't change",
          after['scores']['economic_stewardship'][1] == 'N/A')
    check("force-remask masked the second federal-only cell too",
          after['scores']['foreign_policy_restraint'][1] == 'N/A')
    sidecar = h.tmpdir / 'scripts' / 'relevel-removed-answers.md'
    check("force-remask logged the removed answers",
          sidecar.exists() and 'force-remask' in sidecar.read_text())


def main():
    h = Harness()
    try:
        test_same_level_dry_run(h)
        test_expect_mismatch_refuses(h)
        test_seat_conflict_refuses(h)
        test_local_office_family_not_falsely_blocked(h)
        test_local_office_family_blocked_when_same(h)
        test_office_narrative_refused(h)
        test_unrecognized_jurisdiction_refused(h)
        test_background_prepended_not_clobbered(h)
        test_next_election_computed_correctly(h)
        test_level_change_remasks_only_changed_cells(h)
        test_removed_answer_logged_to_sidecar(h)
        test_force_remask_fixes_mistiered_record(h)
    finally:
        h.cleanup()
    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
