#!/usr/bin/env python3
"""
scripts/fix-stale-active-2026-12-04.py -- CID SRC-1204-STALE-ACTIVE (round 6).

Fixes the "stale pre-election default status" backlog flagged (but not fixed) by
round 5 (ROSTER-RECONCILE-FINDINGS-2026-12-04.md): federal House/Senate CANDIDATE
records that still carry status='active' (presenting them as a live or winning
2026 candidate) although the Nov 3, 2026 election is over and they did not win
the seat they ran for.

Rebuilt independently this round (not trusting round 5's "~185" estimate) by
cross-referencing every federal House/Senate record against a fresh seat-by-seat
winner table (same method as build_seat_table.py), then individually web-verified
batch-by-state against official/aggregate results pages (Ballotpedia, NYT/AP,
state SOS, local news) before any record below was classified. Full verification
notes, per-state sources, and the HELD list are in
~/.openclaw/shared-memory/context/congress-handover-2027/STALE-ACTIVE-FINDINGS-2026-12-04.md.

THREE action classes (never touches scores, never deletes a record):

  1. MARK_LOST -- a candidate who lost (general or primary) or withdrew/is not
     running, but whose status is still 'active'. Fix: status -> 'lost' (the
     convention this scorecard already uses 267+ times for exactly this case).
     candidacy_status is NOT changed -- it already correctly says lost_primary /
     not_running / lost / general_candidate / primary_candidate, which is itself
     accurate as a historical record of HOW they are out; only the stale `status`
     flag (which drives Find My Reps / citizen.html) was wrong.

  2. PROMOTE -- a candidate whose status was stuck at the ambiguous pre-election
     default (general_candidate/primary_candidate) who ACTUALLY WON the general
     election (confirmed independently via NYT/AP/Ballotpedia/local news -- their
     own record was never updated either way). Fix: status -> 'member_elect',
     candidacy_status -> 'won'.

  3. DEMOTE -- the sitting incumbent counterpart of a PROMOTE case: their own
     record was never touched by any apply-results-*.py pass because nothing
     flagged them as a loser (they still looked like the correctly-reelected
     incumbent). Fix: status -> 'lame_duck' (still serving until noon Jan 3,
     2027), candidacy_status -> 'lost'.

Usage:
    python3 scripts/fix-stale-active-2026-12-04.py --dry-run     # preview only
    python3 scripts/fix-stale-active-2026-12-04.py --apply       # writes

Idempotent: a record already at its target status/candidacy_status is skipped
(0 actions on a second run against the same data).
"""
import argparse
import json
import shutil
import sys
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCORECARD = REPO_ROOT / 'data' / 'scorecard.json'
CID = 'SRC-1204-STALE-ACTIVE'
TODAY = date.today().isoformat()

# ---------------------------------------------------------------------------
# Class 1: MARK_LOST. slug -> one-line verification note (source cited; full
# per-state source URLs are in the dated findings doc, not repeated here).
MARK_LOST = {
    # AZ
    'shawnna-bolick': "Never appeared on AZ-01 R primary ballot (Ballotpedia AZ-01 2026 roster); absent, consistent with own not_running pattern.",
    'alexander-kolodin': "Confirmed absent from AZ-01 ballot (Ballotpedia); own note: pivoted to AZ SecState.",
    'gina-swoboda': "Confirmed absent from AZ-01 ballot (Ballotpedia); own note: withdrew Feb 2026.",
    'thomas-galvin': "Confirmed absent from AZ-01 ballot (Ballotpedia); own note: declined 2025-09-30.",
    'mark-robert-gordon': "Confirmed absent from AZ-01 D primary ballot (Ballotpedia).",
    'brian-del-vecchio': "Confirmed absent from AZ-01 D primary ballot (Ballotpedia); own note: withdrew.",
    'mike-gross-az-05': "Ballotpedia AZ-05 R primary: \"Did not make the ballot.\" Mark Lamb won the seat.",
    'carter-weeks': "Ballotpedia AZ-06 D primary: \"Did not make the ballot.\" JoAnna Mendoza won the primary and seat.",
    'kirsten-engel': "Confirmed not on AZ-06 2026 ballot (Ballotpedia); JoAnna Mendoza is the D nominee/winner.",
    # CA
    'jasmeet-bains': "Ballotpedia CA-22: Bains listed as D primary candidate without the advancing checkmark; Randy Villegas advanced and won the general.",
    'monique-limon-ca-26': "Ballotpedia CA-26: Jacqui Irwin is the confirmed D nominee/general winner; Limón not listed as nominee.",
    'mike-garcia': "Ballotpedia CA-27: George Whitesides (D incumbent) is the confirmed primary/general winner.",
    # CO
    'evan-munsing': "Ballotpedia/Colorado Sun confirm Manny Rutinel (D) is the CO-08 nominee/general winner over incumbent Gabe Evans.",
    'yadira-caraveo': "Same CO-08 seat; Manny Rutinel confirmed nominee/winner, not Caraveo.",
    # FL
    'anthony-sabatini-fl-11': "Ballotpedia: Joe Strada (R) advanced from the Aug 18, 2026 FL-11 Republican primary.",
    'whitney-fox': "Ballotpedia FL-13: Anna Paulina Luna (incumbent) is the confirmed primary/general winner.",
    'joe-gruters-fl-16': "WUSF/Ballotpedia confirm Sydney Gruters (R) won the FL-16 primary and general.",
    'fiona-mcfarland-fl-16': "Same FL-16 seat; Sydney Gruters confirmed winner.",
    'jay-trumbull': "Ballotpedia FL-02: Austin Rogers (R) is the confirmed primary/general winner.",
    'drew-wilson-fl-02': "Same FL-02 seat; Austin Rogers confirmed winner.",
    'mark-douglas-fl-20': "Ballotpedia FL-20: Debbie Wasserman Schultz (D) is the confirmed primary/general winner (moved from old FL-25 number).",
    'lucia-baez-geller': "Ballotpedia FL-27: Maria Elvira Salazar (incumbent) is the confirmed primary/general winner.",
    # GA
    'vernon-jones': "Ballotpedia/knowyourreps.io confirm Jim Kingston (R) won the GA-01 primary and general.",
    'doug-collins-senate-2026': "Ballotpedia U.S. Senate Georgia 2026: Mike Collins (not Doug Collins) won the R primary; Doug Collins did not advance. Jon Ossoff (D, incumbent) won the general.",
    # IA
    'sarah-corkery': "Ballotpedia IA-02: Lindsay James (D) is the confirmed D primary/general winner.",
    'lanon-baccam': "Ballotpedia IA-03: Sarah Trone Garriott (D) is the confirmed D primary/general winner.",
    'joshua-smith-ia-senate': "Josh Turek (D) confirmed IA Senate winner over Ashley Hinson (round 3 findings); Joshua Smith not the nominee.",
    'nathan-sage': "Same IA Senate seat; Josh Turek confirmed D nominee/winner, not Sage.",
    'clint-twedt-ball': "Own note confirms: lost 6/2/2026 D primary (IA-02) to Lindsay James.",
    'rob-sand-senate': "Own note flags this as a data-error record (Rob Sand never ran for this seat); Josh Turek is the confirmed IA Senate winner.",
    # IL
    'robin-kelly': "Ballotpedia: Juliana Stratton won the Mar 17, 2026 IL Senate D primary (11-way field incl. Kelly); Donna Miller won the open IL-02 seat Kelly vacated.",
    'raja-krishnamoorthi': "Same IL Senate primary; Stratton confirmed winner. Melissa Bean won the open IL-08 seat Krishnamoorthi vacated.",
    'robert-crandall-il-senate': "Juliana Stratton (D) confirmed IL Senate general winner; Crandall (R) not the winner either way.",
    # KS
    'sharice-davids-senate': "KCUR/primarydemocrats.com confirm Adam Hamilton (D) won the KS Senate primary and the Nov. 3 general over Roger Marshall.",
    # LA (LA-06 seat itself remains UNSETTLED -- runoff Dec 12 -- this fix only
    # corrects Graves's own status, per the Cleo Fields precedent in round 3)
    'garret-graves-2026': "Confirmed not one of the two Dec. 12, 2026 LA-06 runoff candidates (Chauna Banks D / Blake Miguez R, per Phase 3 findings) -- eliminated in the Nov. 3 jungle primary round.",
    'bill-cassidy': "Wikipedia/NYT confirm Julia Letlow (R) won the 2026 LA Senate seat; Cassidy lost renomination.",
    'john-fleming-senate-2026': "Same LA Senate primary; Julia Letlow confirmed winner, not Fleming.",
    # ME
    'james-clark-me-02': "Ballotpedia confirms Paul LePage won the open ME-02 seat (Golden retired); Clark not the nominee.",
    'joe-baldacci': "Same ME-02 seat; Paul LePage confirmed winner.",
    'austin-theriault': "Same ME-02 seat; Paul LePage confirmed winner.",
    'janet-mills-senate-2026': "Wikipedia confirms Troy Jackson (D) won the 2026 ME Senate D primary and general over Susan Collins; Mills lost the primary to Jackson.",
    # MI
    'tripp-adams': "Ballotpedia MI-10: \"Did not make the ballot\" (D primary); Christina Hines won.",
    'brian-steven-jaye': "Ballotpedia MI-10: \"Did not make the ballot\" (D primary); Christina Hines won.",
    'casey-armitage': "Ballotpedia MI-10: \"Did not make the ballot\" (R primary).",
    'robert-lulgjuraj': "Ballotpedia MI-10: noted \"(unofficially withdrew)\" from the R primary.",
    'carl-marlinga-2026': "Ballotpedia MI-10 D primary roster; Christina Hines confirmed nominee/winner.",
    'haley-stevens': "Own note confirms: sitting MI-11 Rep who ran for Senate and LOST; Abdul El-Sayed confirmed MI Senate winner. (Her district/jurisdiction fields still read MI-11 House -- flagged separately below, not fixed by this script.)",
    'paul-hudson': "Ballotpedia MI-03: Hillary Scholten (D incumbent) confirmed primary/general winner.",
    'elyon-badger': "Ballotpedia MI-07: \"Did not make the ballot\" (D primary); William Lawrence won.",
    'josh-cowen': "Ballotpedia MI-07: noted withdrew 2025; William Lawrence won.",
    'alexandra-prieditis': "Ballotpedia MI-07: \"Did not make the ballot\" (D primary); William Lawrence won.",
    'muhammad-salman-rais': "Ballotpedia MI-07: noted withdrew; William Lawrence won.",
    'curtis-hertel': "Ballotpedia MI-07: \"Did not make the ballot\" (D primary); William Lawrence won.",
    'joe-tate-mi-senate': "Abdul El-Sayed (D) confirmed MI Senate primary/general winner; Tate not the nominee.",
    'mike-duggan-senate': "Same MI Senate race; Abdul El-Sayed confirmed winner.",
    # MN
    'tyler-kistner': "Angie Craig (D incumbent) confirmed MN-02 winner; own note already says not_running.",
    'tad-jude': "Ballotpedia: Kelly Morrison (D) confirmed MN-03 winner.",
    'jen-schultz': "Pete Stauber (R incumbent) confirmed MN-08 winner.",
    # MO
    'jim-ingram-mo-06': "Ballotpedia: Chris Stigall (R) won the Aug 4, 2026 MO-06 R primary (5-way field).",
    'gena-ross': "Same MO-06 R primary; Chris Stigall confirmed winner.",
    # MS
    'mike-espy-senate-2026': "Scott Colom confirmed as the 2026 D Senate nominee (CNN); Espy lost that primary.",
    # MT
    'charles-walking-child': "Daily Montanan: Kurt Alme (R) won the MT Senate R primary; Walking Child did not.",
    'monica-tranel-mt-senate': "Kurt Alme confirmed MT Senate winner; Tranel not the nominee/winner.",
    # NC
    'wiley-nickel-senate': "NYT confirms Roy Cooper (D) won the NC Senate seat; Nickel lost that D primary.",
    # NH
    'jared-sullivan-nh-senate': "Chris Pappas (D) confirmed NH Senate winner (round 1-3 findings); own note already says lost 2026 NH primary.",
    # NJ
    'rajesh-mohan-nj-03': "ballotexplained.com: Michael P. McGuire (R) is the actual 2026 NJ-03 general-ballot Republican, not Mohan; Herb Conaway (D incumbent) won.",
    # NM
    'yvette-herrell': "NYT/currentargus.com confirm Gabriel Vasquez (D incumbent) won NM-02; Herrell not the winner.",
    # NV
    'mark-robertson': "Dina Titus (D incumbent) confirmed NV-01 winner; Robertson is the 2024-nominee repeat challenger, not 2026 winner.",
    'drew-johnson': "Susie Lee (D incumbent) confirmed NV-03 winner.",
    'john-lee-nv-04': "Steven Horsford (D incumbent) confirmed NV-04 winner.",
    # NY
    'john-avlon': "Nick LaLota (R incumbent) confirmed NY-01 winner; Avlon lost that D primary (not on ballot).",
    'micah-bergdale': "Ballotpedia NY-12: \"Did not make the ballot\" (D primary, suspended May 2026 per own note).",
    'john-sullivan-ny-17': "Cait Conley confirmed NY-17 D nominee/winner; Sullivan not on ballot.",
    'mondaire-jones': "Same NY-17 seat; Cait Conley confirmed winner.",
    'alison-esposito-ny-18': "Pat Ryan (D incumbent) confirmed NY-18 winner.",
    'marc-molinaro': "Josh Riley (D incumbent) confirmed NY-19 winner.",
    'mike-roth-ny-19': "Same NY-19 seat; Josh Riley confirmed winner.",
    'allen-caruso': "Anthony Constantino (R) confirmed NY-21 winner (Syracuse.com); Caruso withdrew to run for NY SecState per own note.",
    'blake-gendebien': "Syracuse.com/political.org confirm Anthony Constantino (R) narrowly defeated Gendebien 49.9%-47.7% in the NY-21 general.",
    'dylan-hewitt-ny-21': "Same NY-21 seat; Anthony Constantino confirmed winner; Hewitt withdrew/suspended per own note.",
    'brandon-williams': "John Mannion (D incumbent) confirmed NY-22 winner.",
    'taylor-darling': "Laura Gillen (D incumbent) confirmed NY-04 winner; own note already says not_running.",
    'gian-jones': "Same NY-04 seat; Laura Gillen confirmed winner.",
    # OH
    'kevin-coughlin': "Emilia Sykes (D incumbent) confirmed OH-13 winner.",
    'derek-merrin': "CBS/Ballotpedia confirm Marcy Kaptur (D incumbent) defeated Derek Merrin in the OH-09 general rematch.",
    # OK
    'gary-ty-england': "KOCO confirms Kevin Hern won the OK Senate R primary early; England did not.",
    'madison-horn-ok-senate': "Kevin Hern (R) confirmed OK Senate winner; Horn not the Democratic nominee/winner either way.",
    # PA
    'ashley-ehasz': "Bob Harvie (D) confirmed PA-01 primary/general winner.",
    'rob-mercuri': "Chris Deluzio (D incumbent) confirmed PA-17 winner.",
    'morgan-cephas': "Christopher Rabb (D) confirmed PA-03 general winner; Cephas not on the PA-03 primary roster (Ballotpedia).",
    # SC
    'jenny-costa-honeycutt': "Live5News/WSAV/mace.house.gov confirm Nancy Lacore (D) defeated Jenny Costa Honeycutt (R) in the SC-01 general; Honeycutt's own campaign conceded.",
    'mac-deford': "Nancy Lacore confirmed SC-01 D nominee/general winner, not Deford (SC-01 D primary runoff loser).",
    'darline-graham-nordone': "Own note already states: LOST Nov 3 2026 SC Senate general to Annie Andrews.",
    # TN
    'craig-ballin': "Johnny Garrett (R) confirmed TN-06 winner over Mike Croley; Ballin lost the D primary that produced Croley as nominee.",
    'mike-croley': "NYT/WKRN/Nashville Banner confirm Johnny Garrett (R) defeated Mike Croley (D) in the TN-06 general.",
    'jason-knight-tn-07': "Matt Van Epps confirmed TN-07 winner (round 2-3 findings); own note says did not advance.",
    'stewart-parks': "Same TN-07 seat; Matt Van Epps confirmed winner.",
    'jay-reedy': "Same TN-07 seat; Matt Van Epps confirmed winner.",
    'david-jones-tn-07': "Same TN-07 seat; Matt Van Epps confirmed winner.",
    'james-new-tn-09': "Brent Taylor confirmed TN-09 winner (round 1 findings, Steve Cohen retirement seat).",
    # TX
    'marquette-greene-scott': "poliwave.com/NYT/civic-align.com confirm Trever Nehls (R) defeated Marquette Greene-Scott (D) in the TX-22 general.",
    'jessica-cisneros': "Henry Cuellar (D incumbent) confirmed TX-28 winner; Cisneros is the repeat primary challenger (2020/2022/2026), own note consistent.",
    'ken-paxton-senate': "CBS/Texas Tribune confirm James Talarico (D) defeated incumbent AG Ken Paxton (R) in the TX Senate general -- own candidacy_status already correctly says 'lost'; only the stale status flag needed fixing.",
    # UT
    'jonny-larsen': "99chambers.app/knowyourreps.io/sltrib.com confirm Mike Kennedy (R incumbent) defeated Jonny Larsen (D) 53.1%-39.3% in UT-04.",
    # VA
    'hailey-dollar': "Bobby Scott (D incumbent) confirmed VA-03 winner; Dollar not on the VA-03 ballot (Ballotpedia).",
    'jason-brown-ii': "Jennifer McClellan (D incumbent) confirmed VA-04 winner; Brown listed \"did not make the ballot\" (independent).",
    'justin-goodman': "Same VA-04 seat; Jennifer McClellan confirmed winner; Goodman not on the ballot.",
    'andre-kersey': "Same VA-04 seat; Jennifer McClellan confirmed winner; Kersey not on the ballot.",
    'chris-register': "John McGuire (R incumbent) confirmed VA-05 winner; Register appeared on the general ballot as a write-in independent and lost (not simply 'not running' -- candidacy_status corrected to 'lost', see below).",
    'john-gray-va-07': "Eugene Vindman (D incumbent) confirmed VA-07 winner; Gray \"did not make the ballot\" (R primary, withdrew per own note).",
    'darius-mayfield': "Same VA-07 seat; Eugene Vindman confirmed winner; Mayfield \"did not make the ballot\".",
    'waverly-washington': "Same VA-07 seat; Eugene Vindman confirmed winner; Washington \"did not make the ballot\", withdrew per own note.",
    'yesli-vega': "Same VA-07 seat; Eugene Vindman confirmed winner; Vega not on the 2026 ballot at all (own note: not running, sitting county supervisor).",
    'craig-ennis': "Same VA-07 seat; Eugene Vindman confirmed winner; Ennis not on the ballot.",
    'michael-jackson': "Morgan Griffith (R incumbent) confirmed VA-09 winner; Jackson listed \"did not make the ballot\" (independent, VA-09 general).",
    'hung-cao-senate-2026': "Mark Warner (D incumbent) confirmed VA Senate winner (Wikipedia); Cao ran in 2024, not 2026 -- now Acting Navy Secretary per own note, consistent with not_running.",
    # WA
    'leslie-lewallen': "Marie Gluesenkamp Perez (D incumbent) confirmed WA-03 winner.",
    'john-duresky': "99chambers.app/polling-desk.com/Ballotpedia confirm Amanda McKinney (R) defeated John Duresky (D) in the WA-04 general.",
    # WI
    'peter-barca': "Mitchell Berman confirmed WI-01 winner (round 1-2 findings).",
    'fred-clark-wi-07': "fox9.com/NYT/Ballotpedia confirm Michael Alfonso (R) defeated Fred Clark (D) in the WI-07 general.",
    'paul-wassgren': "Michael Alfonso confirmed WI-07 winner; Wassgren not on ballot (own note: not running).",
    # WY
    'scott-morrow-wy-senate': "Wikipedia confirms Harriet Hageman (R) defeated James W. Byrd (D) in the WY Senate general; Morrow lost the D primary that produced Byrd as nominee.",
}

# Class 1b: same MARK_LOST action, but candidacy_status is ALSO corrected (the
# existing value was contradicted by the evidence, not just the status field).
MARK_LOST_CS_FIX = {
    'chris-register': 'lost',  # was 'not_running' -- he was actually on the VA-05 general ballot as a write-in and lost, confirmed via Ballotpedia.
}

# Class 2: PROMOTE (ambiguous general_candidate/primary_candidate default that
# was actually a WIN never recorded). slug -> verification note.
PROMOTE = {
    'bob-brooks-pa-07': "Ballotpedia/NYT/WFMZ/mcall.com/CBS all confirm Bob Brooks (D) defeated incumbent Ryan Mackenzie (R) in the PA-07 general, Nov 3 2026.",
    'paige-cognetti': "Ballotpedia PA-08 page confirms Paige Cognetti (D) is the general-election winner over incumbent Rob Bresnahan Jr. (R).",
    'janelle-stelson': "Ballotpedia/spotlightpa.org/WGAL/FOX43 confirm Janelle Stelson (D) defeated incumbent Scott Perry (R) in the PA-10 general, Nov 3 2026.",
    'rebecca-bennett-nj-07': "NYT/usatoday.com/fox5ny.com confirm Rebecca Bennett (D) defeated incumbent Thomas Kean Jr. (R) in the NJ-07 general, flipping the seat.",
    'rebecca-cooke': "fox9.com/CBS/knowyourreps.io confirm Rebecca Cooke (D) defeated incumbent Derrick Van Orden (R) in the WI-03 general, Nov 3 2026.",
}

# Class 3: DEMOTE. slug -> verification note (same source as the PROMOTE
# counterpart above -- each pair was confirmed together).
DEMOTE = {
    'ryan-mackenzie': "Confirmed lost PA-07 to Bob Brooks (D) in the Nov 3 2026 general -- see bob-brooks-pa-07 PROMOTE note. Record was stuck on the pre-election incumbent_seeking_reelection default.",
    'rob-bresnahan': "Confirmed lost PA-08 to Paige Cognetti (D) in the Nov 3 2026 general -- see paige-cognetti PROMOTE note.",
    'scott-perry': "Confirmed lost PA-10 to Janelle Stelson (D) in the Nov 3 2026 general -- see janelle-stelson PROMOTE note.",
    'thomas-kean-jr': "Confirmed lost NJ-07 to Rebecca Bennett (D) in the Nov 3 2026 general -- see rebecca-bennett-nj-07 PROMOTE note.",
    'derrick-van-orden': "Confirmed lost WI-03 to Rebecca Cooke (D) in the Nov 3 2026 general -- see rebecca-cooke PROMOTE note.",
}


def find_by_slug(cands, slug):
    return next((c for c in cands if c.get('slug') == slug), None)


def add_note(c, text):
    p = c.setdefault('profile', {})
    note = f"{TODAY} — Stale-active correction ({CID}): {text}"
    existing = p.get('confidence_note') or ''
    if note not in existing:
        p['confidence_note'] = (existing + ' · ' if existing else '') + note


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--dry-run', action='store_true')
    mode.add_argument('--apply', action='store_true')
    args = ap.parse_args()

    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']

    actions = []
    missing = []

    for slug, note in MARK_LOST.items():
        c = find_by_slug(cands, slug)
        if c is None:
            missing.append(slug)
            continue
        new_cs = MARK_LOST_CS_FIX.get(slug)
        if c.get('status') == 'lost' and (new_cs is None or c.get('candidacy_status') == new_cs):
            continue  # already applied
        actions.append(('MARK_LOST', c, note, new_cs))

    for slug, note in PROMOTE.items():
        c = find_by_slug(cands, slug)
        if c is None:
            missing.append(slug)
            continue
        if c.get('status') == 'member_elect' and c.get('candidacy_status') == 'won':
            continue
        actions.append(('PROMOTE', c, note, None))

    for slug, note in DEMOTE.items():
        c = find_by_slug(cands, slug)
        if c is None:
            missing.append(slug)
            continue
        if c.get('status') == 'lame_duck' and c.get('candidacy_status') == 'lost':
            continue
        actions.append(('DEMOTE', c, note, None))

    print(f"=== fix-stale-active-2026-12-04.py — {'DRY RUN' if args.dry_run else 'APPLY'} ===")
    print(f"MARK_LOST candidates: {len(MARK_LOST)}  PROMOTE: {len(PROMOTE)}  DEMOTE: {len(DEMOTE)}")
    print(f"Actions needed this run: {len(actions)}")
    if missing:
        print(f"!!! {len(missing)} slug(s) not found in scorecard — NOT applied, needs human check:")
        for s in missing:
            print(f"    {s}")

    for kind, c, note, new_cs in actions:
        before = (c.get('status'), c.get('candidacy_status'))
        if kind == 'MARK_LOST':
            target_status, target_cs = 'lost', (new_cs if new_cs else c.get('candidacy_status'))
        elif kind == 'PROMOTE':
            target_status, target_cs = 'member_elect', 'won'
        else:
            target_status, target_cs = 'lame_duck', 'lost'
        print(f"  {kind}: {c.get('name')} ({c.get('slug')}) [{c.get('state')}"
              f"{'-' + str(c.get('district')) if c.get('district') else ' Senate'}] "
              f"status {before[0]!r}->{target_status!r}, candidacy_status {before[1]!r}->{target_cs!r}")
        print(f"      {note}")
        if args.apply:
            c['status'] = target_status
            c['candidacy_status'] = target_cs
            add_note(c, note)

    if args.apply:
        if not actions:
            print("\nNo changes to write.")
            return
        backup = SCORECARD.parent / f'scorecard.json.bak-stale-active-{TODAY}'
        shutil.copy2(SCORECARD, backup)
        print(f"\nBackup written: {backup} (gitignored, not committed)")
        SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
        print(f"Wrote {SCORECARD}")
        print("\nNEXT STEPS:")
        print("  python3 build-data.py && python3 generate-profiles.py && python3 build-category-pages.py")
        print("  python3 build-sitemap-xml.py && python3 build-search-index.py")
        print("  python3 test-scorecard-invariants.py --quick")
        print("  git add -A -- candidates data")
        print(f"  git commit -m 'fix(scorecard): stale-active federal candidate sweep ({CID})'")


if __name__ == '__main__':
    main()
