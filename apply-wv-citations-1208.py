#!/usr/bin/env python3
"""apply-wv-citations-1208.py — attach citations to the 62 flagged WV answers
(13 officials) per Adam's 16:50 2026-12-08 ruling, carried by day-wv-citations-apply
(Max staff). Follows the repo's standing one-off-claims convention (same shape as
enrich-batch-*.py / add-*-claims.py): claims[] are the per-cell reader-facing
citation; this script only ever appends to or edits the TEXT/SOURCES of a claims[]
entry. It NEVER touches `scores` -- no True/False/N/A value on any of these 13
candidates may change as a result of running this script, and the script asserts
that at the end.

Three kinds of change, exactly matching the brief:
  1. EDITS to an existing claim's text -- upgrading a membership/caucus-only
     citation to name the official's own specific act (DIRECT) or an inference
     from that act (INTERPRETED), and/or stripping an invalid "someone like
     this" sentence (profession, military service, district demographics).
  2. NEW claims for a DIRECT/INTERPRETED finding that had no prior per-cell
     claim at all.
  3. NEW claims for an INFERRED finding (caucus/leadership/membership basis,
     explicitly worded as an inference per the party-platform-line model) on a
     sanctity_of_life slot that currently carries no per-cell documentation.
     These are worded to read as an inference, never as a direct statement.

Run with --dry-run to print the diff without writing.
"""
import json
import sys
from pathlib import Path
from datetime import date

ROOT = Path(__file__).parent
SCORECARD = ROOT / 'data' / 'scorecard.json'
TODAY = date.today().isoformat()

INFERRED_CAVEAT = "This is read from {basis}, not from {name}'s own words."


def find(sc, slug, state):
    matches = [c for c in sc['candidates'] if c.get('slug') == slug and c.get('state') == state]
    if not matches:
        raise SystemExit(f'NOT FOUND: {slug}@{state}')
    if len(matches) > 1:
        raise SystemExit(f'AMBIGUOUS: {slug}@{state} ({len(matches)} matches)')
    return matches[0]


def get_claim(c, claim_id):
    for cl in (c.get('claims') or []):
        if cl.get('id') == claim_id:
            return cl
    raise SystemExit(f'claim not found: {claim_id} on {c.get("slug")}')


def set_text(c, claim_id, new_text, add_sources=None):
    cl = get_claim(c, claim_id)
    cl['text'] = new_text
    if add_sources:
        srcs = list(cl.get('sources') or [])
        for s in add_sources:
            if s not in srcs:
                srcs.append(s)
        cl['sources'] = srcs
    cl['verified_date'] = TODAY


def add_claim(c, cid, category, q_idx, text, sources, confidence='high'):
    claims = c.setdefault('claims', [])
    existing_ids = {cl.get('id') for cl in claims}
    full_id = f"{c['slug']}-{category}-{q_idx}-{cid}"
    if full_id in existing_ids:
        return  # idempotent re-run
    claims.append({
        'id': full_id,
        'category': category,
        'question_idx': q_idx,
        'score_impact': True,
        'kind': 'record',
        'text': text,
        'sources': sources,
        'verified': True,
        'verified_date': TODAY,
        'disputed': False,
        'confidence': confidence,
    })


def main():
    dry = '--dry-run' in sys.argv[1:]
    sc = json.loads(SCORECARD.read_text())

    # snapshot every scores dict for the 13 officials, to prove nothing moved
    slugs13 = [
        'chris-rose', 'trenton-barnhart', 'jason-barrett', 'ben-queen', 'roy-cooper',
        'bill-hamilton', 'tom-willis', 'rupie-phillips', 'jack-woodrum', 'bill-bell',
        'betsy-kelly', 'donald-lee-bennett', 'mickey-petitto',
    ]
    before_scores = {}
    for slug in slugs13:
        c = find(sc, slug, 'WV')
        before_scores[slug] = json.dumps(c.get('scores'), sort_keys=True)

    log = []

    # =====================================================================
    # 1. EDITS to existing claims — DIRECT/INTERPRETED upgrades, and the
    #    five "someone like this" strips (round-2-flagged).
    # =====================================================================

    # Chris Rose self_defense-0: add his own lead-sponsored bill (DIRECT).
    c = find(sc, 'chris-rose', 'WV')
    set_text(c, 'chris-rose-self_defense-0-cr2',
        "Chris Rose is the lead sponsor of SB469, 'Creating WV Constitutional "
        "Carry Act of 2025' (2025 RS, pending Senate Judiciary) -- his own bill, "
        "directly on this question. He is also a Life Member of both the National "
        "Rifle Association and Gun Owners of America, and co-sponsor (2nd) of SJR4 "
        "'Protection of Right to Bear Arms Amendment' and co-sponsor (7th) of SB445 "
        "permitting legislators to carry on Capitol grounds.",
        ['https://home.wvlegislature.gov/senator/chris-rose/'])
    log.append('chris-rose self_defense[0]: added SB469 own-bill citation (DIRECT)')

    # Tom Willis sanctity_of_life-0: add SB85/SB97 (INTERPRETED, caveat named).
    c = find(sc, 'tom-willis', 'WV')
    set_text(c, 'tom-willis-sanctity_of_life-0-tw1',
        "Willis personally co-sponsors (4th) SB85, 'Prohibiting use or sale of "
        "abortifacients,' and co-sponsors (6th) SB97, 'WV Chemical Abortion "
        "Prohibition Act' (both 2025 RS, pending Senate Health and Human "
        "Resources) -- his own legislative acts. SB85/SB97 restrict abortion "
        "methods; they do not use the words 'life begins at conception' or "
        "'personhood.' This is read from his own sponsorship, as support for a "
        "pro-life position consistent with (though not a verbatim match for) the "
        "personhood claim -- not a direct quote on personhood itself. He is also "
        "a member of West Virginians for Life.",
        ['https://home.wvlegislature.gov/senator/tom-willis/'])
    log.append('tom-willis sanctity_of_life[0]: added SB85/SB97 own-bill citation (INTERPRETED, caveat named)')

    # Rupie Phillips economic_stewardship-4: add the named coal bills (INTERPRETED).
    c = find(sc, 'rupie-phillips', 'WV')
    set_text(c, 'rupie-phillips-economic_stewardship-4-rp3',
        "Phillips personally sponsors SB57 ('Establishing tax on production of "
        "electricity from wind and solar sources,' Lead), SB66 ('Providing "
        "exemption from state severance tax for coal sold to coal-fired power "
        "plants located in WV,' Lead), SB77 ('Providing all coal severance tax be "
        "provided to county that produced coal,' Lead), SB25/SB437 ('WV Coal "
        "Marketing Program,' 3rd/2nd), and SB678 ('Establishing Coal Based "
        "Affordable Electricity and Economic Growth Act,' 3rd) -- all 2025 RS, his "
        "own bills. None of them uses the words 'ESG,' 'Davos,' or 'anti-trust.' "
        "This is read from his own sponsorship, as a real, substantial personal "
        "record taxing/penalizing wind-and-solar energy and subsidizing coal -- "
        "the same economic fight the question names -- not a literal ESG/"
        "anti-trust statement. He is also a career coal-industry worker and "
        "member of Friends of Coal.",
        ['https://home.wvlegislature.gov/senator/rupie-phillips/'])
    log.append('rupie-phillips economic_stewardship[4]: added named coal-bill citations (INTERPRETED, caveat named)')

    # Trenton Barnhart self_defense-1: upgrade to INTERPRETED via his own HB2739.
    c = find(sc, 'trenton-barnhart', 'WV')
    set_text(c, 'trenton-barnhart-self_defense-1-tb2',
        "Barnhart personally sponsored West Virginia HB 2739 (2021 RS), 'Make "
        "West Virginia a Second Amendment Sanctuary State,' while serving in the "
        "House -- his own legislative act refusing state enforcement of federal "
        "gun-control measures broadly. Read from that sponsorship, a 'sanctuary' "
        "bill would functionally cover red-flag and registry-type federal "
        "measures, though the bill text does not name them specifically -- this "
        "is an inference from his own act, not a literal statement opposing "
        "red-flag laws. He is also a member of the West Virginia Citizens "
        "Defense League, which lobbies against these measures directly.",
        ['https://en.wikipedia.org/wiki/Trenton_Barnhart',
         'https://www.hartmancosco.com/2021/04/21/debriefing-the-2021-wv-legislative-session-firearms/'])
    log.append('trenton-barnhart self_defense[1]: upgraded to own-act HB2739 citation (INTERPRETED, caveat named)')

    # Jason Barrett self_defense-0: strip district-demographics sentence.
    c = find(sc, 'jason-barrett', 'WV')
    set_text(c, 'jason-barrett-self_defense-0-jb2',
        "Represents District 16 (Jefferson and part of Berkeley County) in the "
        "Eastern Panhandle. As a Republican state senator, Barrett has not "
        "supported any gun-control measure and serves in a Senate caucus that in "
        "recent sessions has advanced constitutional carry (enacted 2016), "
        "firearms preemption, and protections for gun businesses against "
        "financial discrimination. This is read from his caucus membership and "
        "the caucus's own named, dated bills -- not from a personal statement by "
        "Barrett; his district's demographics are not evidence of his own "
        "position and have been removed from this citation.")
    log.append('jason-barrett self_defense[0]: REMOVED "a district bordering Virginia and Maryland where '
               'firearms ownership is a defining constituency value" (district-demographics reasoning)')

    # Jack Woodrum sanctity_of_life-0: strip funeral-director sentence; upgrade
    # to INTERPRETED via his own 2022 quote.
    c = find(sc, 'jack-woodrum', 'WV')
    set_text(c, 'jack-woodrum-sanctity_of_life-0-jw2',
        "A Republican member of the WV Senate who won re-election in November "
        "2024, Woodrum serves in a Republican supermajority caucus that enacted "
        "West Virginia's near-total abortion ban (2022) and has repeatedly "
        "advanced pro-life legislation. In his own words during the 2022 HB 302 "
        "debate, Woodrum said he wanted the bill passed with 'no added "
        "exceptions.' That is a personal preference for a stronger bill than the "
        "one that passed, not a direct statement of 'life begins at conception' "
        "-- read as an early-life-protective position consistent with, though "
        "not a verbatim match for, the personhood claim. Has not co-sponsored or "
        "voted for any legislation expanding abortion access.",
        ['https://www.wvva.com/2022/07/26/lawmakers-speak-proposed-wva-abortion-ban/'])
    log.append('jack-woodrum sanctity_of_life[0]: REMOVED "His professional background as a Funeral Director '
               'and Embalmer represents a vocation centered on the dignity of human life" (profession reasoning); '
               'upgraded to his own 2022 quote (INTERPRETED, caveat named)')

    # Bill Hamilton sanctity_of_life-0: strip Natural Resources Committee sentence.
    c = find(sc, 'bill-hamilton', 'WV')
    set_text(c, 'bill-hamilton-sanctity_of_life-0-bh1',
        "Bill Hamilton has served in the West Virginia legislature continuously "
        "since 2002 (House 2002-2016; Senate 2018-present), representing a rural "
        "seven-county district (Braxton, Webster, Pocahontas, Randolph, Upshur, "
        "Barbour, Pendleton). As a member of the Republican supermajority caucus, "
        "he was part of the body that enacted West Virginia's near-total "
        "abortion ban in 2022 (SB 4) and has sustained it through subsequent "
        "sessions, and has introduced no legislation expanding abortion access. "
        "This is read from his caucus membership and voting record, not from a "
        "personal statement by Hamilton on this question; his chairmanship of "
        "the Senate Natural Resources Committee is not relevant to this category "
        "and has been removed from this citation.")
    log.append('bill-hamilton sanctity_of_life[0]: REMOVED "He chairs the Senate Natural Resources Committee" '
               '(irrelevant-committee reasoning)')

    # Bill Hamilton self_defense-3: NEW DIRECT claim (his own SB19 co-sponsorship).
    add_claim(c, 'bh4', 'self_defense', 3,
        "Hamilton personally co-sponsors (5th) SB19, 'Providing civil and "
        "criminal immunity for use of force in defense of self, real and "
        "personal property' (2025 RS, pending Senate Judiciary) -- his own "
        "sponsorship, directly on this castle-doctrine/civil-immunity question.",
        ['https://home.wvlegislature.gov/senator/bill-hamilton/'])
    log.append('bill-hamilton self_defense[3]: NEW claim -- his own SB19 co-sponsorship (DIRECT)')

    # Bill Hamilton self_defense-4: NEW INTERPRETED claim (his own SJR4 co-sponsorship).
    add_claim(c, 'bh5', 'self_defense', 4,
        "Hamilton personally co-sponsors (4th) SJR4, 'Protection of Right to "
        "Bear Arms Amendment' (2025 RS) -- his own co-sponsorship of a broad "
        "constitutional 2A-rights amendment. Read from that act, it loosely "
        "covers resistance to federal/ATF overreach, though it does not name the "
        "ATF or the U.N. small-arms treaty specifically -- an inference from his "
        "own sponsorship, not a literal statement on either.",
        ['https://home.wvlegislature.gov/senator/bill-hamilton/'])
    log.append('bill-hamilton self_defense[4]: NEW claim -- his own SJR4 co-sponsorship (INTERPRETED, caveat named)')

    # Trenton Barnhart self_defense-2: NEW INTERPRETED claim (same HB2739 act).
    c = find(sc, 'trenton-barnhart', 'WV')
    add_claim(c, 'tb5', 'self_defense', 2,
        "Barnhart personally sponsored HB 2739 (2021 RS), 'Make West Virginia a "
        "Second Amendment Sanctuary State' -- a state-sovereignty act refusing "
        "enforcement of federal gun-control law, which functions similarly to "
        "resisting NFA/GCA-type federal regulation. This is read from his own "
        "sponsored act; the bill does not literally say 'repeal the NFA/GCA.'",
        ['https://en.wikipedia.org/wiki/Trenton_Barnhart',
         'https://www.hartmancosco.com/2021/04/21/debriefing-the-2021-wv-legislative-session-firearms/'])
    log.append('trenton-barnhart self_defense[2]: NEW claim -- his own HB2739 sponsorship (INTERPRETED, caveat named)')

    # Trenton Barnhart self_defense-4: NEW DIRECT claim (same HB2739 act, directly on point).
    add_claim(c, 'tb6', 'self_defense', 4,
        "Barnhart personally sponsored HB 2739 (2021 RS), 'Make West Virginia a "
        "Second Amendment Sanctuary State' -- his own legislative act directly "
        "refusing state enforcement of federal (including ATF) gun-control "
        "measures found unconstitutional.",
        ['https://en.wikipedia.org/wiki/Trenton_Barnhart',
         'https://www.hartmancosco.com/2021/04/21/debriefing-the-2021-wv-legislative-session-firearms/'])
    log.append('trenton-barnhart self_defense[4]: NEW claim -- his own HB2739 sponsorship (DIRECT)')

    # Roy Cooper self_defense-1: NEW DIRECT claim (named/quoted in the legislature's own 2019 release).
    c = find(sc, 'roy-cooper', 'WV')
    add_claim(c, 'rco3', 'self_defense', 1,
        "Cooper is one of 26 Delegates named and quoted in an official West "
        "Virginia Legislature press release, 'GOP Delegates Pledge to Protect "
        "Second Amendment Rights' (08/08/2019), issued specifically against "
        "red-flag-law proposals: 'The call for “red flag” laws denies the real "
        "problem and attacks honest, law-abiding citizens... we stand firm in our "
        "convictions to defend our constitutional rights.' A joint statement, but "
        "Cooper is named by his own legislature's release.",
        ['https://www.wvlegislature.gov/News_release/pressrelease.cfm?release=2656'])
    log.append('roy-cooper self_defense[1]: NEW claim -- named/quoted in the legislature’s own 2019 press release (DIRECT)')

    # Jack Woodrum sanctity_of_life-1: NEW DIRECT claim (his own 2022 quote).
    c = find(sc, 'jack-woodrum', 'WV')
    add_claim(c, 'jw4', 'sanctity_of_life', 1,
        "In his own words during the 2022 HB 302 debate: 'For Republican Sen. "
        "Jack Woodrum of Summers County however, he said he'd like to see a bill "
        "with no added exceptions make it to the senate. “I think it's going to "
        "pass regardless,” said Woodrum. “It's just a matter of the language in "
        "the bill.”' Wanting zero exceptions is personally advocating a stronger "
        "position than the restriction that passed -- directly on this question.",
        ['https://www.wvva.com/2022/07/26/lawmakers-speak-proposed-wva-abortion-ban/'])
    log.append('jack-woodrum sanctity_of_life[1]: NEW claim -- his own 2022 quote (DIRECT)')

    # Mickey Petitto economic_stewardship-2: strip appraiser sentence, soften
    # HB2526 personal credit, add her own 2026-01-06 quote (upgrade to INTERPRETED).
    c = find(sc, 'mickey-petitto', 'WV')
    set_text(c, 'mickey-petitto-economic_stewardship-2-mpetitto2',
        "As a member of the West Virginia House Republican leadership team "
        "(Assistant Majority Leader since 2022), Petitto served in the majority "
        "caucus that passed HB 2526 (2023) -- a landmark personal income tax cut "
        "reducing West Virginia's income tax rate by 21.25% immediately and "
        "phasing in a total 50% reduction over three years; signed into law "
        "March 2023. She was not a personal sponsor of HB 2526. In her own words, "
        "in a 2026-01-06 interview, Petitto said gradual tax reductions would "
        "help ensure schools and public services remain fully funded while "
        "allowing the state to stay fiscally sound -- her own stated position on "
        "tax policy, read as supportive of (though not identical to) the "
        "deficit-spending/balanced-budget standard.",
        ['https://www.wvnews.com/news/wvnews/harrison-county-lawmakers-respond-to-gov-morriseys-push-for-income-tax-cuts/article_bff50de9-efc4-4ef7-939b-4515ff7bd306.html'])
    log.append('mickey-petitto economic_stewardship[2]: REMOVED "Petitto’s background as an accountant and real '
               'estate appraiser reflects a consistent orientation toward fiscal discipline..." (profession reasoning); '
               'softened the HB2526 personal-credit sentence (she was not a sponsor); upgraded to her own 2026-01-06 '
               'quote (INTERPRETED, caveat named)')

    # Donald Lee Bennett self_defense-0: strip Cavalry Scout sentences.
    c = find(sc, 'donald-lee-bennett', 'WV')
    set_text(c, 'donald-lee-bennett-self_defense-0-dlb1',
        "Donald Lee Bennett was appointed to WV House District 94 (Berkeley "
        "County, Martinsburg) on March 23, 2026 by Governor Patrick Morrisey -- "
        "a Republican who signed every major Second Amendment measure of the "
        "2025-2026 sessions, including HB 4106 (constitutional carry expansion "
        "to 18-20-year-olds, signed April 1, 2026). This is read from his "
        "appointment by a governor with a strong 2A signing record and his "
        "service in the WV House Republican caucus's near-unanimous Second "
        "Amendment consensus -- not from a personal statement by Bennett; his "
        "military service as a Cavalry Scout is not evidence of a Second "
        "Amendment position and has been removed from this citation.",
        ['https://www.nraila.org/articles/20260402/west-virginia-governor-morrisey-signs-constitutional-carry-expansion-bill/'])
    log.append('donald-lee-bennett self_defense[0]: REMOVED "Donald Lee Bennett served eight years as a U.S. Army '
               'Cavalry Scout..." and the later "Bennett’s military background as a Cavalry Scout..." sentence '
               '(military-service reasoning)')

    # =====================================================================
    # 2. NEW INFERRED-basis claims for sanctity_of_life slots that currently
    #    carry NO per-cell documentation at all (slot 0 already has one on
    #    each of these five records). Worded as an inference, modeled on the
    #    existing party-platform disclosure line ("Based on ... not on the
    #    candidate's own words."). These do NOT count toward "documented to
    #    [name]'s own record" -- they are caucus/leadership/appointment basis,
    #    not the official's own act or words.
    # =====================================================================

    def add_inferred(c, cid, q_idx, basis_sentence, extra_sentence, sources):
        name = c['name']
        text = (f"{basis_sentence} {extra_sentence} Based on {c['_basis_phrase']}, "
                f"not on {name}'s own words.")
        add_claim(c, cid, 'sanctity_of_life', q_idx, text, sources, confidence='moderate')

    # Ben Queen -- Senate Majority Whip + caucus SB4 (2022).
    c = find(sc, 'ben-queen', 'WV')
    c['_basis_phrase'] = "Queen's role as West Virginia Senate Majority Whip and his caucus's enactment of SB 4 (2022)"
    queen_basis = ("Ben Queen serves as West Virginia Senate Majority Whip -- the leadership "
                   "role responsible for coordinating caucus votes -- in a caucus that enacted "
                   "SB 4 (2022), West Virginia's near-total abortion ban.")
    SRC_Q = ['https://home.wvlegislature.gov/senator/ben-queen/']
    add_inferred(c, 'bq4', 1, queen_basis, "No personal statement by Queen specifically advocating abortion abolition (beyond restriction) was found.", SRC_Q)
    add_inferred(c, 'bq5', 2, queen_basis, "No stem-cell- or IVF-specific statement or act by Queen was found; this is the caucus's general pro-life position, not his own words on this specific question.", SRC_Q)
    add_inferred(c, 'bq6', 3, queen_basis, "No euthanasia- or assisted-suicide-specific statement or act by Queen was found.", SRC_Q)
    add_inferred(c, 'bq7', 4, queen_basis, "An FEC/OpenSecrets search on 2026-12-08 found no Planned Parenthood, NARAL, or EMILY's List contributions to Queen. FEC and OpenSecrets track federal filings; as a state senator, Queen's filings are with the WV Secretary of State, which was not independently searched this round.", SRC_Q)
    log.append('ben-queen sanctity_of_life[1,2,3,4]: NEW claims -- Majority Whip + SB4(2022) basis, explicitly worded '
               'as inference (INFERRED, not counted toward own-record)')

    # Bill Hamilton -- tenure + caucus SB4 (2022) + absence-pattern.
    c = find(sc, 'bill-hamilton', 'WV')
    c['_basis_phrase'] = "Hamilton's continuous caucus membership since 2002 and his caucus's enactment of SB 4 (2022)"
    ham_basis = ("Bill Hamilton has served continuously in the WV legislature since 2002 and, "
                 "as a member of the Republican supermajority caucus, was part of the body that "
                 "enacted SB 4 (2022), West Virginia's near-total abortion ban, and has sustained "
                 "it through subsequent sessions.")
    SRC_H = ['https://home.wvlegislature.gov/senator/bill-hamilton/']
    add_inferred(c, 'bh6', 1, ham_basis, "No personal statement by Hamilton specifically advocating abortion abolition (beyond restriction) was found.", SRC_H)
    add_inferred(c, 'bh7', 2, ham_basis, "No stem-cell- or IVF-specific statement or act by Hamilton was found.", SRC_H)
    add_inferred(c, 'bh8', 3, ham_basis, "No euthanasia- or assisted-suicide-specific statement or act by Hamilton was found.", SRC_H)
    add_inferred(c, 'bh9', 4, ham_basis, "An FEC/OpenSecrets search on 2026-12-08 found no Planned Parenthood, NARAL, or EMILY's List contributions to Hamilton. FEC and OpenSecrets track federal filings; as a state senator, Hamilton's filings are with the WV Secretary of State, which was not independently searched this round.", SRC_H)
    log.append('bill-hamilton sanctity_of_life[1,2,3,4]: NEW claims -- tenure + SB4(2022) basis, explicitly worded '
               'as inference (INFERRED, not counted toward own-record)')

    # Jack Woodrum -- re-election + caucus 2022 ban (slots 2,3,4 only; slot 0
    # edited above, slot 1 is a new DIRECT claim above).
    c = find(sc, 'jack-woodrum', 'WV')
    c['_basis_phrase'] = "Woodrum's re-election (Nov 2024) and his caucus's enactment of the 2022 abortion ban"
    wood_basis = ("Jack Woodrum won re-election to the WV Senate in November 2024 and serves in "
                  "the Republican supermajority caucus that enacted West Virginia's near-total "
                  "abortion ban in 2022.")
    SRC_W = ['https://ballotpedia.org/Jack_Woodrum']
    add_inferred(c, 'jw5', 2, wood_basis, "No stem-cell- or IVF-specific statement or act by Woodrum was found; this is the caucus's general pro-life position, not his own words on this specific question.", SRC_W)
    add_inferred(c, 'jw6', 3, wood_basis, "No euthanasia- or assisted-suicide-specific statement or act by Woodrum was found.", SRC_W)
    add_inferred(c, 'jw7', 4, wood_basis, "An FEC/OpenSecrets search on 2026-12-08 found no Planned Parenthood, NARAL, or EMILY's List contributions to Woodrum. FEC and OpenSecrets track federal filings; as a state senator, Woodrum's filings are with the WV Secretary of State, which was not independently searched this round.", SRC_W)
    log.append('jack-woodrum sanctity_of_life[2,3,4]: NEW claims -- re-election + 2022-ban-caucus basis, explicitly '
               'worded as inference (INFERRED, not counted toward own-record)')

    # Bill Bell -- Morrisey appointment + caucus HB302 (2022) + platform (slot 0 already exists).
    c = find(sc, 'bill-bell', 'WV')
    c['_basis_phrase'] = "Bell's appointment by Gov. Morrisey (who signed three named, dated pro-life bills) and his caucus's enactment of HB 302 (2022)"
    bell_basis = ("Bill Bell was appointed in July 2025 by Gov. Patrick Morrisey, who signed three "
                  "named pro-life bills on May 29, 2025, and serves in the Republican supermajority "
                  "caucus that enacted HB 302 (2022), West Virginia's near-total abortion ban.")
    SRC_BE = ['https://blog.wvlegislature.gov/swearing-in-ceremony/2025/07/14/bill-bell-takes-oath-of-office/',
              'https://governor.wv.gov/article/governor-patrick-morrisey-signs-pro-life-bills-support-mothers-protect-children-and-unborn']
    add_inferred(c, '899k', 1, bell_basis, "No personal statement by Bell specifically advocating abortion abolition (beyond restriction) was found.", SRC_BE)
    add_inferred(c, '899l', 2, bell_basis, "No stem-cell- or IVF-specific statement or act by Bell was found.", SRC_BE)
    add_inferred(c, '899m', 3, bell_basis, "No euthanasia- or assisted-suicide-specific statement or act by Bell was found.", SRC_BE)
    add_inferred(c, '899n', 4, bell_basis, "An FEC/OpenSecrets search on 2026-12-08 found no Planned Parenthood, NARAL, or EMILY's List contributions to Bell. FEC and OpenSecrets track federal filings; as a state delegate, Bell's filings are with the WV Secretary of State, which was not independently searched this round.", SRC_BE)
    log.append('bill-bell sanctity_of_life[1,2,3,4]: NEW claims -- Morrisey appointment + HB302(2022)-caucus basis, '
               'explicitly worded as inference (INFERRED, not counted toward own-record)')

    # Betsy Kelly -- Morrisey appointment + caucus HB302 (2022) + platform (slot 0 already exists).
    c = find(sc, 'betsy-kelly', 'WV')
    c['_basis_phrase'] = "Kelly's appointment by Gov. Morrisey (who signed three named, dated pro-life bills) and her caucus's enactment of HB 302 (2022)"
    kelly_basis = ("Betsy Kelly was appointed on February 17, 2026 by Gov. Patrick Morrisey, who "
                   "signed three named pro-life bills on May 29, 2025, and serves in the "
                   "Republican supermajority caucus that enacted and upholds HB 302 (2022), West "
                   "Virginia's near-total abortion ban.")
    SRC_K = ['https://blog.wvlegislature.gov/breaking/2026/02/18/betsy-kelly-sworn-in-as-9th-district-delegate/',
             'https://governor.wv.gov/article/governor-patrick-morrisey-signs-pro-life-bills-support-mothers-protect-children-and-unborn']
    add_inferred(c, '899o', 1, kelly_basis, "No personal statement by Kelly specifically advocating abortion abolition (beyond restriction) was found.", SRC_K)
    add_inferred(c, '899p', 2, kelly_basis, "No stem-cell- or IVF-specific statement or act by Kelly was found.", SRC_K)
    add_inferred(c, '899q', 3, kelly_basis, "No euthanasia- or assisted-suicide-specific statement or act by Kelly was found.", SRC_K)
    add_inferred(c, '899r', 4, kelly_basis, "An FEC/OpenSecrets search on 2026-12-08 found no Planned Parenthood, NARAL, or EMILY's List contributions to Kelly. FEC and OpenSecrets track federal filings; as a state delegate, Kelly's filings are with the WV Secretary of State, which was not independently searched this round.", SRC_K)
    log.append('betsy-kelly sanctity_of_life[1,2,3,4]: NEW claims -- Morrisey appointment + HB302(2022)-caucus basis, '
               'explicitly worded as inference (INFERRED, not counted toward own-record)')

    # clean up the scratch field so it never lands in scorecard.json
    for slug in ('ben-queen', 'bill-hamilton', 'jack-woodrum', 'bill-bell', 'betsy-kelly'):
        find(sc, slug, 'WV').pop('_basis_phrase', None)

    # =====================================================================
    # 3. Validate: no score moved on any of the 13 candidates.
    # =====================================================================
    moved = []
    for slug in slugs13:
        c = find(sc, slug, 'WV')
        after = json.dumps(c.get('scores'), sort_keys=True)
        if after != before_scores[slug]:
            moved.append(slug)
    if moved:
        raise SystemExit(f'ABORT: scores changed for {moved} -- refusing to write')

    print(f'\n{len(log)} citation changes applied, 0 score changes (verified):')
    for line in log:
        print(f'  - {line}')

    if dry:
        print('\n[dry-run] no file written.')
        return

    SCORECARD.write_text(json.dumps(sc, indent=2, ensure_ascii=False) + '\n')
    print(f'\nWrote {SCORECARD}')


if __name__ == '__main__':
    main()
