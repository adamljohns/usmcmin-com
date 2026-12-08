#!/usr/bin/env python3
"""test-scorecard-invariants.py — regression guard for the RESOLUTE scoring pipeline.

Every bug this suite covers was found in PRODUCTION, on a public scorecard of named
officials, days-to-months after it started doing damage. Each one was invisible because
nothing asserted the invariant it broke. Run this before shipping engine changes and
from the QA cron.

    python3 test-scorecard-invariants.py          # data + engine invariants
    python3 test-scorecard-invariants.py --quick  # skip the engine round-trip

Exit 0 = all pass. Exit 1 = at least one invariant broken (details printed).
"""
import json, os, re, subprocess, sys, tempfile

REPO = os.path.dirname(os.path.abspath(__file__))
SCORECARD = os.path.join(REPO, "data", "scorecard.json")
FAILS, PASSES = [], []


def check(name, ok, detail=""):
    (PASSES if ok else FAILS).append(name)
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"\n          {detail}" if detail and not ok else ""))


def backed(c):
    """Answered cells carrying documentation — MUST mirror generate-profiles.backed_answer_count."""
    sc = c.get("scores") or {}
    s = set()
    for cat, rp in (c.get("answer_footnotes") or {}).items():
        arr = sc.get(cat) or []
        for qi, r in enumerate(rp or []):
            if r and qi < len(arr) and arr[qi] in (True, False):
                s.add((cat, qi))
    for cl in (c.get("claims") or []):
        cat, qi = cl.get("category"), cl.get("question_idx")
        arr = sc.get(cat) or []
        if cat is not None and isinstance(qi, int) and qi < len(arr) and arr[qi] in (True, False):
            s.add((cat, qi))
    return len(s)


def main():
    quick = "--quick" in sys.argv
    sc = json.load(open(SCORECARD))
    C = sc["candidates"]
    print(f"scorecard: {len(C)} candidates\n")

    # 1. GRADE INTEGRITY (2026-08-18): 2,499 A-grade profiles rested on <5 documented
    #    answers while averaging 35.8 answered cells — party scaffolding shown as an A.
    #    The site withholds a letter below 5 documented; assert the field the guard reads
    #    still exists and that the two definitions agree.
    gp = open(os.path.join(REPO, "generate-profiles.py")).read()
    check("grade guard: MIN_BACKED_FOR_GRADE present in generate-profiles",
          "MIN_BACKED_FOR_GRADE" in gp and "backed_answer_count" in gp,
          "the documented-answer requirement was removed — undocumented A's would return")
    bsi = open(os.path.join(REPO, "build-search-index.py")).read()
    check("grade guard: search index applies the same guard (table must match profiles)",
          "backed_answer_count" in bsi)

    # 2. CAVEAT BANNER (2026-08-18): the banner matched the exact string 'party_default',
    #    so 925 A-grade 'archetype_party_default' records rendered with NO warning.
    check("caveat banner: fires for archetype/party_default variants, not one exact string",
          "'party_default' in confidence" in gp or "in confidence" in gp,
          "banner is exact-match again — archetype_party_default records show no caveat")

    # 3. CITATION PRESERVATION (2026-08-26): answer_footnotes was rebuilt from the current
    #    dossier and assigned wholesale, so an apply touching one category deleted every
    #    other category's citations while scores kept the answers.
    rr = open(os.path.join(REPO, "refine-records.py")).read()
    check("engine: preserved answers carry their prior citations forward",
          "old_af" in rr and "prev_refs" in rr,
          "citation carry-forward removed — incremental applies will strip citations again")
    check("engine: footnote ids seeded from existing (no id collision/overwrite)",
          "url_to_fnid = {v.get('url')" in rr or "seeded" in rr.lower())

    # 4. AMBIGUOUS SLUGS (2026-06): 26 bare slugs are shared (mark-johnson x3 OH/MN/AR).
    #    The engine must SKIP an ambiguous bare slug, never apply to the last match.
    check("engine: ambiguous bare slugs are skipped, not guessed",
          "AMBIGUOUS" in rr and "slug_matches" in rr)

    # 5. CONFIDENCE DEFAULT (2026-07-16): refine-records stamps evidence_<tier> on any
    #    profile written without an explicit confidence — banking a source silently
    #    promoted 3 unscored records to "evidence-reviewed".
    check("engine: evidence_<tier> default still gated on an explicit confidence key",
          "'confidence' not in prof" in rr)

    # 6. INSPECTION GATE (2026-08-26): flagged polarity must not auto-apply.
    eng = open(os.path.join(REPO, "legiscan-rollcall-engine.py")).read()
    check("rollcall: polarity gate writes .FLAGGED and exits 2",
          "FLAGGED" in eng and "allow-flagged" in eng)
    check("rollcall: veto list consulted before classification",
          "rollcall-vetoes.json" in eng and "vetoed_bill" in eng)

    # 6b. VOTE GRAMMAR SINGLE SOURCE. Chamber vote grammar is the #1 hidden blocker (NH
    #     looked barren purely because its House abbreviates OTP/OTPA/ITL). It lived in two
    #     copies that drifted — the hunter treated second reading as final while the engine
    #     treats it as a fallback, so the hunter proposed bills the engine rejected.
    hunt = open(os.path.join(REPO, "rollcall-marquee-hunt.py")).read()
    check("grammar: defined once in rollcall_grammar.py",
          os.path.exists(os.path.join(REPO, "rollcall_grammar.py")))
    check("grammar: engine + hunter import it instead of re-declaring",
          "rollcall_grammar" in eng and "rollcall_grammar" in hunt
          and "FINAL_RC = re.compile" not in eng and "FINAL = re.compile" not in hunt,
          "a local copy of the vote patterns reappeared — they will drift again")
    check("rollcall: score math lives in rollcall_score.py (engine imports it)",
          os.path.exists(os.path.join(REPO, "rollcall_score.py")) and "rollcall_score" in eng,
          "ITL / contested / polarity math left the shared module — fixture tests would lie")
    check("rollcall: --refresh-classifications flag exists (cache otherwise makes re-sweeps silent no-ops)",
          "--refresh-classifications" in eng)
    cr = open(os.path.join(REPO, "commit_refinement.py")).read()
    check("commit_refinement: stashes uncommitted work before reset --hard",
          "stash" in cr and "restore_stash" in cr,
          "reset --hard is back to wiping collaborators' working-tree edits")

    # 7. VETO LIST INTEGRITY: entries only grow. A concurrent writer erased two on 8/26.
    v = json.load(open(os.path.join(REPO, "rollcall-vetoes.json")))["vetoed"]
    check(f"vetoes: list is populated ({len(v)} bills)", len(v) >= 60,
          "veto list shrank — a concurrent writer may have clobbered it; use add-veto.py")
    check("vetoes: safe merge writer exists (never hand-edit the JSON)",
          os.path.exists(os.path.join(REPO, "add-veto.py")))

    # ── DATA INVARIANTS ──────────────────────────────────────────────────────────
    # 8. No record may claim evidence while showing an entirely undocumented rubric.
    bad = [c for c in C
           if ((c.get("profile") or {}).get("confidence") or "").startswith("evidence")
           and backed(c) == 0
           and any(v in (True, False) for arr in (c.get("scores") or {}).values() for v in arr)]
    # Threshold was <=35 while a backlog of citation-stripped records existed; that backlog
    # was cleared 2026-08-30 (25 demoted to archetype_party_default after roll-call
    # re-documentation was attempted and failed). Any new violation is a live defect: a
    # record telling the public it is evidence-reviewed while showing nothing to back it.
    check(f"data: evidence-labelled records carry >=1 documented answer ({len(bad)} violations)",
          len(bad) == 0,
          f"e.g. {[c['slug'] for c in bad[:5]]} — re-document them, or demote the label")

    # 9. Scores must only hold true/false/null/'N/A'.
    junk = [(c["slug"], v) for c in C for arr in (c.get("scores") or {}).values()
            for v in arr if v not in (True, False, None, "N/A")]
    check(f"data: score cells are true/false/null/N-A only ({len(junk)} bad)", not junk, str(junk[:3]))

    # 10. A CANDIDATE-ONLY record that lost must not sit in the active pool.
    #     Deliberately NOT every lost record: a SITTING officeholder who lost a bid for
    #     another office (TX Rep Cecil Bell lost a primary; Sheriff Bianco lost the
    #     governor primary) is still serving, and retiring them would erase real officials
    #     from the scorecard. A test that cries wolf gets ignored, which is worse than no
    #     test — so this only flags records with no seat of their own.
    def candidate_only(c):
        off = (c.get("office") or "")
        if "sitting" in off.lower():
            return False
        return bool(re.search(r"nominee", off, re.I) or re.search(r"\(20\d\d[^)]*candidate", off, re.I))
    ghost = [c for c in C if (c.get("status") or "active") == "active"
             and c.get("candidacy_status") in ("lost", "lost_general") and candidate_only(c)]
    check(f"data: candidate-only records that lost are not active ({len(ghost)})", len(ghost) == 0,
          str([c["slug"] for c in ghost[:5]]))

    # 11. ENGINE ROUND-TRIP: a one-category dossier must not strip other categories.
    if not quick:
        target = next((c for c in C if len([k for k, r in (c.get("answer_footnotes") or {}).items()
                                            if any(r)]) >= 2), None)
        if not target:
            check("engine round-trip: citations survive a single-category apply", True, "(no multi-cat record)")
        else:
            cats_before = {k for k, r in (target.get("answer_footnotes") or {}).items() if any(r)}
            one = sorted(cats_before)[0]
            dpath = os.path.join(REPO, "refinements", "_invariant_probe.json")
            json.dump({"_meta": {"author": "invariant-test", "date": "test", "note": "probe"},
                       "reset_unspecified": False,
                       "records": {f"{target['slug']}@{target.get('state') or ''}": {
                           "profile": {"confidence": (target.get("profile") or {}).get("confidence")},
                           "evidence": {one: {"0": {"v": True,
                                                    "src": ["https://example.invalid/probe"],
                                                    "note": "invariant probe"}}}}}},
                      open(dpath, "w"), indent=1)
            r = subprocess.run(["/opt/homebrew/bin/python3", "refine-records.py", dpath, "--dry-run"],
                               cwd=REPO, capture_output=True, text=True)
            os.remove(dpath)
            check("engine round-trip: single-category dry-run applies without error",
                  "record(s) refined" in r.stdout and "ABORT" not in r.stdout,
                  (r.stdout or r.stderr)[-300:])

        # 11b. CAMPAIGN_WEBSITE GUARD (2026-12-02, CID MBP-1202-CITSEL): MBP-1201-MILL-W1
        #      banked 557 chamber-roster/sheriff-directory URLs straight into
        #      profile.campaign_website through this exact apply path. The engine must
        #      now reject one (never write it), bank it into `sources` instead, and keep
        #      applying the rest of the dossier (log-and-continue, not an ABORT -- one bad
        #      URL in an otherwise-good nightly batch must not block everything else).
        probe2 = next(iter(C), None)
        if probe2:
            dpath2 = os.path.join(REPO, "refinements", "_invariant_probe_cw.json")
            bad_url = "https://ballotpedia.org/Minnesota_State_Senate"
            json.dump({"_meta": {"author": "invariant-test", "date": "test", "note": "cw probe"},
                       "records": {f"{probe2['slug']}@{probe2.get('state') or ''}": {
                           "profile": {"confidence": (probe2.get("profile") or {}).get("confidence"),
                                       "campaign_website": bad_url}}}},
                      open(dpath2, "w"), indent=1)
            r2 = subprocess.run(["/opt/homebrew/bin/python3", "refine-records.py", dpath2, "--dry-run"],
                                cwd=REPO, capture_output=True, text=True)
            os.remove(dpath2)
            check("engine guard: a roster/office campaign_website is REJECTED, not written",
                  "REJECTED" in r2.stdout and "roster_only" in r2.stdout and bad_url in r2.stdout,
                  (r2.stdout or r2.stderr)[-400:])
            check("engine guard: the rejection is a logged issue, not a dossier ABORT",
                  "record(s) refined" in r2.stdout and "ABORT" not in r2.stdout,
                  (r2.stdout or r2.stderr)[-300:])

    # 12. ROLLCALL FIXTURES: the predicates the engine now imports, plus ITL / credit-trap
    #     / polarity-gate cases that used to exist only as comments. Fast; no network.
    fx = subprocess.run(["/opt/homebrew/bin/python3", "test-rollcall-engine.py"],
                        cwd=REPO, capture_output=True, text=True)
    check("rollcall fixtures: test-rollcall-engine.py",
          fx.returncode == 0,
          (fx.stdout or fx.stderr)[-400:])

    # 13. CONTACT-BLOCK IDENTITY (2026-12-02, MBP-1202-EMAILS): enrich-from-openstates.py's
    #     --legacy matching index was keyed by (state, district) with no chamber check, so a
    #     state Senate seat and a state House/Assembly seat sharing the same district NUMBER
    #     could collide; once the correct lower-chamber record was already enriched (and so
    #     excluded from the match pool), the Senate record silently absorbed the Assembly
    #     member's email/phone/office/openstates_id/sources. Hit 18 NV Senate + 13 WI Senate
    #     records in production. Guard both the fix and the symptom.
    efo = open(os.path.join(REPO, "enrich-from-openstates.py")).read()
    check("enrich-from-openstates: legacy-mode index never admits a Senate seat "
          "(source YAMLs are lower-chamber only)",
          "'senat' in off_label" in efo and "continue  # never a match target" in efo)
    check("enrich-from-openstates: a matched target is removed from its pool "
          "(no reuse across YAMLs in one run)",
          "matches.remove(target)" in efo)

    GENERIC_LOCAL_PREFIXES = ('info', 'office', 'clerk', 'board', 'contact', 'admin',
                              'comments', 'constituent', 'district', 'help', 'webmaster',
                              'committee', 'speaker', 'caucus', 'press', 'media', 'rep0',
                              'rep1', 'secretary', 'chair')

    def _name_tokens(nm):
        nm = re.sub(r"[.'\-]", ' ', (nm or '').lower())
        return [t for t in nm.split() if t not in ('jr', 'sr', 'ii', 'iii', 'iv')]

    by_email_state = {}
    for c in C:
        em = ((c.get("profile") or {}).get("email") or "").strip().lower()
        if not em or "@" not in em:
            continue
        local = em.split("@")[0]
        local_clean = re.sub(r"[^a-z]", "", local)
        if any(local_clean.startswith(g) for g in GENERIC_LOCAL_PREFIXES):
            continue  # shared office inbox, not a personal address
        if not re.search(r"state (senator|representative|assembly|house|delegate)", (c.get("office") or ""), re.I):
            continue  # only state-legislative personal addresses are in scope here
        by_email_state.setdefault((em, c.get("state")), []).append(c)

    collisions = [(k, v) for k, v in by_email_state.items() if len({x['name'] for x in v}) > 1]
    check(f"data: no two distinct state legislators share one personal email ({len(collisions)} collision(s))",
          len(collisions) == 0,
          str([(k[0], [x['name'] for x in v]) for k, v in collisions[:5]]))

    # 14. WEBSITE IDENTITY (2026-12-02, MBP-1202-EMAILS follow-up): the same chamber-blind
    #     match bug also copied phone/office/website wholesale. phone and profile.office text
    #     routinely and LEGITIMATELY repeat across officials who share a Capitol suite, a
    #     caucus phone line, or (NH/Idaho) one directory page by design — sampled GA, MA, NM,
    #     ID, OK against official pages on 2026-12-02 and confirmed legitimate, so those fields
    #     are deliberately NOT guarded here (a literal duplicate check would cry wolf constantly
    #     and get ignored). Website URLs are different: most state-legislature bio URLs encode
    #     the official's own surname (palegis.us/.../rep-<surname>, legis.wisconsin.gov/senate/
    #     NN/<surname>, <surname>.asmdc.org). Catch the case the email check doesn't: two
    #     different state legislators sharing one website whose URL plainly names a THIRD
    #     person's surname that matches neither of them.
    def _url_surname_tokens(url):
        u = (url or '').lower()
        u = re.sub(r'https?://', '', u)
        return set(re.findall(r'[a-z]{4,}', u))

    by_website_state = {}
    for c in C:
        w = (c.get('website') or '').strip()
        if not w:
            continue
        by_website_state.setdefault((w, c.get('state')), []).append(c)
    url_collisions = []
    for (w, st), lst in by_website_state.items():
        names = {x['name'] for x in lst}
        if len(names) <= 1:
            continue
        toks = _url_surname_tokens(w)
        # does the URL's own text contain ONE of these officials' surname and NOT the other(s)?
        surnames = [_name_tokens(x['name'])[-1] if _name_tokens(x['name']) else '' for x in lst]
        if any(len(s) >= 4 and s in toks for s in surnames) and not all(len(s) >= 4 and s in toks for s in surnames):
            url_collisions.append((w, st, [x['name'] for x in lst]))
    check(f"data: no state legislator's website names a different official by surname "
          f"({len(url_collisions)} collision(s))",
          len(url_collisions) == 0,
          str(url_collisions[:5]))

    # 15. OWN-RECORD KIND EXCLUSION (2026-12-08, MBP-1208-WV-INFERRED): a claim whose
    #     `kind` is 'party_platform' or 'inferred' is a real, named basis but it is the
    #     PARTY'S or the CAUCUS/APPOINTER'S record, not the official's own vote/bill/quote
    #     -- it must never be counted by documented_own_record_count() even though it DOES
    #     count toward the looser backed_answer_count(). (The fault this guards: the first
    #     cut of the 2026-12-08 WV citation pass attached 19 caucus/appointment-basis claims
    #     at kind='record' -- the default -- and the public page immediately overstated
    #     Betsy Kelly's and Ben Queen's "documented to own record" count by exactly that many.)
    import importlib.util
    spec = importlib.util.spec_from_file_location("genprof_invariant", os.path.join(REPO, "generate-profiles.py"))
    genprof = importlib.util.module_from_spec(spec)
    sys.path.insert(0, REPO)
    spec.loader.exec_module(genprof)

    _synthetic = {
        "name": "Test Candidate",
        "scores": {"self_defense": [True, True, True, None, None]},
        "claims": [
            {"category": "self_defense", "question_idx": 0, "kind": "record"},
            {"category": "self_defense", "question_idx": 1, "kind": "party_platform"},
            {"category": "self_defense", "question_idx": 2, "kind": "inferred"},
        ],
    }
    own = genprof.documented_own_record_count(_synthetic)
    backed_ct = genprof.backed_answer_count(_synthetic)
    check("own-record guard: documented_own_record_count counts only the plain-kind cell (1), "
          "not the party_platform or inferred cells",
          own == 1, f"got {own}, expected 1")
    check("backed guard (contrast): backed_answer_count counts ALL THREE cells (3) -- "
          "party_platform and inferred both still clear the looser backing bar",
          backed_ct == 3, f"got {backed_ct}, expected 3")

    # Same assertion against the real 2026-12-08 WV data: every one of the 19 claims this
    # task added with kind='inferred' must be excluded from own-record on its real record.
    wv_inferred_ids = {
        'ben-queen-sanctity_of_life-1-bq4', 'ben-queen-sanctity_of_life-2-bq5',
        'ben-queen-sanctity_of_life-3-bq6', 'ben-queen-sanctity_of_life-4-bq7',
        'bill-hamilton-sanctity_of_life-1-bh6', 'bill-hamilton-sanctity_of_life-2-bh7',
        'bill-hamilton-sanctity_of_life-3-bh8', 'bill-hamilton-sanctity_of_life-4-bh9',
        'jack-woodrum-sanctity_of_life-2-jw5', 'jack-woodrum-sanctity_of_life-3-jw6',
        'jack-woodrum-sanctity_of_life-4-jw7',
        'bill-bell-sanctity_of_life-1-899k', 'bill-bell-sanctity_of_life-2-899l',
        'bill-bell-sanctity_of_life-3-899m', 'bill-bell-sanctity_of_life-4-899n',
        'betsy-kelly-sanctity_of_life-1-899o', 'betsy-kelly-sanctity_of_life-2-899p',
        'betsy-kelly-sanctity_of_life-3-899q', 'betsy-kelly-sanctity_of_life-4-899r',
    }
    found_inferred = set()
    wrong_kind = []
    for c in C:
        if c.get('state') != 'WV':
            continue
        for cl in (c.get('claims') or []):
            if cl.get('id') in wv_inferred_ids:
                found_inferred.add(cl['id'])
                if cl.get('kind') != 'inferred':
                    wrong_kind.append((cl['id'], cl.get('kind')))
    check(f"data: all 19 WV 2026-12-08 caucus/appointment-basis claims carry kind='inferred' "
          f"({len(found_inferred)}/19 found, {len(wrong_kind)} wrong-kind)",
          len(found_inferred) == 19 and not wrong_kind,
          str(wrong_kind) or f"only found {len(found_inferred)} of 19")

    print(f"\n{'='*60}\n{len(PASSES)} passed, {len(FAILS)} FAILED")
    if FAILS:
        print("BROKEN INVARIANTS:")
        for f in FAILS:
            print(f"  - {f}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
