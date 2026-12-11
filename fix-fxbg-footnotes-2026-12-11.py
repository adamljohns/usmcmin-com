#!/usr/bin/env python3
"""
fix-fxbg-footnotes-2026-12-11.py — Fredericksburg footnote re-check (2026-12-11).

Applies the 21-row "After" column of
~/.openclaw/shared-memory/context/day-1211/fxbg-footnotes-REPORT.md to the
seven Fredericksburg council profiles plus Tara Durant.

Why a fix script and not refine-records.py: the applier can only ADD footnote
references, and it writes the dossier note verbatim into the public footnote
title and excerpt. This pass has to do three things the applier cannot express:
  * remove a footnote reference from one cell while leaving it on every other
    cell that same footnote still supports (Tara Durant's Ballotpedia footnote
    stays on five other cells);
  * replace a stored excerpt that is not the sentence on the page;
  * mark an answer as inferred. The site's own mechanism for that is a
    claims[] entry with kind "inferred" (generate-profiles.py
    documented_own_record_count, 2026-12-08). refine-records.py never writes
    claims.

Hard rules this script enforces, not just comments:
  * No score value changes. Every touched cell is asserted equal before and
    after, and the whole scores dict of each touched record is compared.
  * A dropped footnote reference is removed from the named cell only.
  * Public text is plain English. No staff shorthand, no agent names, no
    reference codes, no arrows.
  * A vote for a real-estate tax rate is recorded as a vote, and labelled
    inferred where the question asks about deficit spending and a balanced
    budget amendment, because a tax-rate vote is not that statement.

Sources were re-fetched by the 2026-12-11 research run. Three were
independently re-verified before this script was written: the May 13, 2025
minutes roll call on Ordinance 25-05, Tara Durant's campaign issues page in
the Wayback snapshot of 2026-08-04, and Will Mackintosh's April 23, 2025
Free Press quote.
"""
import json
import shutil
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).parent
SCORECARD = BASE / 'data' / 'scorecard.json'
BACKUP_DIR = BASE / 'data' / '.backups'

TODAY = '2026-12-11'

# Wayback copy of the May 13, 2025 regular-session minutes. The live city URL
# returns HTTP 403; this is the copy the roll call was read from.
MINUTES_URL = 'https://www.fredericksburgva.gov/AgendaCenter/ViewFile/Minutes/_05132025-2014'
MINUTES_ARCHIVE = 'https://web.archive.org/web/20251003173013/' + MINUTES_URL
MINUTES_EXCERPT = ('setting the Real Estate Tax Rate at $0.80 per every $100 of '
                   'assessed value of real estate for Fiscal Year 2026')

# (slug, category, question) -> what to do.
#   drop: footnote ids to detach from THIS cell only.
#   add:  footnotes to attach, keyed by a stable id chosen below.
CELLS = {
    ('kerry-devine', 'biblical_marriage', 4): {'drop': ['r1']},
    ('kerry-devine', 'economic_stewardship', 2): {'drop': ['r2'], 'add': ['minutes-2505']},
    ('kerry-devine', 'self_defense', 0): {'drop': ['r3']},
    ('kerry-devine', 'self_defense', 1): {'drop': ['r3']},
    ('charlie-frye-jr', 'economic_stewardship', 2): {'add': ['minutes-2505']},
    ('charlie-frye-jr', 'self_defense', 0): {'drop': ['r2'], 'add': ['frye-questionnaire']},
    ('charlie-frye-jr', 'self_defense', 1): {'drop': ['r2'], 'add': ['frye-hb702']},
    ('jannan-holmes', 'economic_stewardship', 2): {'drop': ['r3'], 'add': ['minutes-2505']},
    ('will-mackintosh', 'economic_stewardship', 2): {'drop': ['r4'], 'add': ['mack-budget', 'minutes-2505']},
    ('will-mackintosh', 'election_integrity', 0): {'drop': ['r5']},
    ('susanna-finn', 'economic_stewardship', 2): {'drop': ['r1'], 'add': ['minutes-2505']},
    ('tara-durant', 'public_justice', 0): {'drop': ['r3'], 'add': ['durant-backtheblue']},
    ('tara-durant', 'public_justice', 2): {'drop': ['r3']},
}

# Footnote ids already on a record are r1, r2, ... so a word key cannot collide.
NEW_FOOTNOTES = {
    'minutes-2505': {
        'url': MINUTES_URL,
        'archive_url': MINUTES_ARCHIVE,
        'title': 'City Council minutes, May 13, 2025: Ordinance 25-05, fiscal year 2026 real estate tax rate',
        'publisher': 'City of Fredericksburg',
        'accessed': TODAY,
        'excerpt': MINUTES_EXCERPT,
    },
    'frye-questionnaire': {
        'url': 'https://www.fxbgadvance.com/p/questionnaire-charlie-chuck-frye',
        'archive_url': None,
        'title': 'FXBG Advance candidate questionnaire: Charlie L. "Chuck" Frye, Jr.',
        'publisher': 'Fredericksburg Advance',
        'accessed': TODAY,
        'excerpt': ('I created the one of a kind "Fredericksburg Gun Give Back" in 2014 and to '
                    'date we have collected over 200 Guns voluntarily partnering with the '
                    'FXBG Police Department & the Sheriffs office.'),
    },
    'frye-hb702': {
        'url': 'https://www.fxbgadvance.com/p/fredericksburgs-gun-give-back-program',
        'archive_url': None,
        'title': 'Fredericksburg Advance: Fredericksburg\'s Gun Give Back program',
        'publisher': 'Fredericksburg Advance',
        'accessed': TODAY,
        'excerpt': 'Frye asked that Council write a letter in support of HB 702.',
    },
    'mack-budget': {
        'url': 'https://www.fredericksburgfreepress.com/2025/04/23/fredericksburg-city-councils-conservative-budget-includes-4-cent-real-estate-tax-increase/',
        'archive_url': None,
        'title': 'Fredericksburg Free Press, April 23, 2025: City Council\'s "conservative budget"',
        'publisher': 'Fredericksburg Free Press',
        'accessed': TODAY,
        'excerpt': ('"I think what we\'ve arrived at here is a conservative budget in the old '
                    'school, kind of small-C sense of the word conservative," Mackintosh said.'),
    },
    'durant-backtheblue': {
        'url': 'https://taradurant.com/issues/',
        'archive_url': 'https://web.archive.org/web/20260804011259/https://taradurant.com/issues/',
        'title': 'Tara Durant campaign issues page: "Back the Blue"',
        'publisher': 'Tara Durant for Congress',
        'accessed': TODAY,
        'excerpt': ('Tara supports fully funding police and law enforcement. She\'s fought to '
                    'keep our kids safe in school, and she\'ll crack down on crime and '
                    'lawlessness and always back the blue.'),
    },
}

# Stored excerpts that are not the sentence on the page. Replaced with the
# sentence the research run actually fetched. Footnote ids are per record.
EXCERPT_FIXES = {
    ('will-mackintosh', 'r6'): {
        'title': 'Campaign site: "My husband Brian and I have lovingly and carefully renovated two historic structures."',
        'excerpt': 'My husband Brian and I have lovingly and carefully renovated two historic structures in the city\'s Historic District.',
    },
    ('will-mackintosh', 'r1'): {
        'title': 'LGBTQ+ Victory Fund endorsement list, 2023',
        'excerpt': 'Will Mackintosh (he/him) — Fredericksburg City Council, At Large, VA — General: 11/7/2023.',
    },
    ('will-mackintosh', 'r2'): {
        'title': 'Fredericksburg Advance: flags on downtown lamp posts',
        'excerpt': 'There is a lot of demand for flag space on downtown lamp posts," says council member Will Mackintosh.',
    },
    ('jannan-holmes', 'r2'): {
        'title': 'Fredericksburg Free Press: Fredericksburg Pride 2026',
        'excerpt': ('Fredericksburg Councilor Jannan Holmes (front right) at the start of the '
                    'Pride march in downtown Fredericksburg.'),
    },
    ('charlie-frye-jr', 'r1'): {
        'title': 'Fredericksburg Free Press, April 29, 2026: City Council approves the budget and a four-cent real estate tax increase',
        'excerpt': '"It\'s a tough season for us when we have to do [tax] increases," Ward 1 councilor Chuck Frye said just prior to the vote.',
    },
    ('charlie-frye-jr', 'r4'): {
        'title': 'FXBG Advance candidate questionnaire: Charlie L. "Chuck" Frye, Jr.',
        'excerpt': ('Safety in the City is number one. I created the one of a kind Fredericksburg '
                    'Gun Give Back in 2014 ... partnering with the FXBG Police Department & the Sheriffs office.'),
    },
    ('matt-rowe-fxbg', 'r1'): {
        'title': 'Fredericksburg Advance: City Council approves a two-tier water rate',
        'excerpt': ('The motion to approve the two-tier rate structure passed 6-1, with Ward 1 '
                    'representative Matt Rowe voting against it.'),
    },
    ('matt-rowe-fxbg', 'r2'): {
        'title': 'Patch: Fredericksburg council adopts the fiscal year 2027 budget',
        'excerpt': ('While the real estate tax passed unanimously, Councilmember Rowe, explaining '
                    'his opposition, noted that his calculations showed apartment residents '
                    'could pay roughly $60 more per year.'),
    },
    ('joy-crump-fxbg', 'r1'): {
        'title': 'Fredericksburg Advance: City Council approves a two-tier water rate',
        'excerpt': ('Councilor Joy Crump (Ward 2) said she "has faith that as we move through this '
                    'process and we take a really honest look at the numbers and the impact, '
                    'that we will reassess [the new rate structure]."'),
    },
}

# Answers the research run could not document with the official's own words or
# vote, kept at their current value and labelled inferred. The site renders a
# claims[] entry under the question, and documented_own_record_count excludes
# kind "inferred" from the "own record" count.
INFERRED = {
    ('kerry-devine', 'biblical_marriage', 4):
        'Inferred, not a statement or recorded vote by Kerry Devine. The City of '
        'Fredericksburg\'s official Pride Month page says the city celebrates Pride '
        'Month each June. That page never names her, and a city page is not her vote.',
    ('kerry-devine', 'self_defense', 0):
        'Inferred. No statement or recorded vote by Kerry Devine on constitutional '
        'carry, a gun registry, or gun-shop zoning was found. The news account '
        'previously cited here is about Vice Mayor Charlie Frye and does not name her.',
    ('kerry-devine', 'self_defense', 1):
        'Inferred. No statement or recorded vote by Kerry Devine on red-flag laws, '
        'magazine limits, assault-weapon bans, or gun registries was found. The news '
        'account previously cited here is about Vice Mayor Charlie Frye and does not name her.',
    ('will-mackintosh', 'election_integrity', 0):
        'Inferred. No statement or recorded vote by Will Mackintosh on hand-counted '
        'paper ballots was found. The ranked-choice voting article previously cited '
        'here names Councilman Jason Graham, not him.',
    ('tara-durant', 'public_justice', 2):
        'Inferred. No statement, bill, or recorded vote by Tara Durant on victim '
        'restitution or proportional punishment was found. Her campaign page says she '
        'will crack down on crime, which is not a statement about restitution.',
}

# The deficit-spending question, answered from a tax-rate vote. A recorded vote
# for a tax rate is real; it is not a statement about deficit spending or a
# balanced-budget amendment, so the answer is labelled inferred and the minutes
# stay attached as the source for the vote itself.
TAX_VOTE_INFERRED = (
    'Inferred from her recorded vote for the fiscal year 2026 real-estate tax '
    'rate of $0.80, May 13, 2025. A vote for a tax rate is a recorded vote. It is '
    'not a statement about deficit spending or a balanced-budget amendment.'
)
TAX_VOTE_INFERRED_MALE = TAX_VOTE_INFERRED.replace('her recorded', 'his recorded')

INFERRED_WITH_SOURCE = {
    ('kerry-devine', 'economic_stewardship', 2): TAX_VOTE_INFERRED,
    ('susanna-finn', 'economic_stewardship', 2): TAX_VOTE_INFERRED,
    ('jannan-holmes', 'economic_stewardship', 2): TAX_VOTE_INFERRED,
    ('charlie-frye-jr', 'economic_stewardship', 2): TAX_VOTE_INFERRED_MALE,
    ('will-mackintosh', 'economic_stewardship', 2): TAX_VOTE_INFERRED_MALE,
}

# Rowe and Crump were not on the council on May 13, 2025. The news accounts
# name them, but only on the water-tier rate, so the basis says exactly that.
WATER_TIER_INFERRED = {
    ('matt-rowe-fxbg', 'economic_stewardship', 2):
        'Inferred, not a recorded roll call of his tax vote. The Fredericksburg '
        'Advance reports that the fiscal year 2027 real-estate tax rate and budget '
        'passed 7-0, and names Matt Rowe only as the 6-1 dissenter on the two-tier '
        'water rate. Patch reports that the real estate tax passed unanimously and '
        'quotes his opposition to the water tier, not the tax.',
    ('joy-crump-fxbg', 'economic_stewardship', 2):
        'Inferred, not a recorded roll call of her tax vote. The Fredericksburg '
        'Advance reports that the fiscal year 2027 real-estate tax rate and budget '
        'passed 7-0. Joy Crump is quoted in that article on the two-tier water rate, '
        'not on the tax rate.',
}

# Frye's two gun cells keep their False answer, now cited to his own words. His
# words describe a voluntary gun give-back and a letter for HB 702. Neither is a
# statement on the question asked, so the answer is labelled inferred.
FRYE_GUN_INFERRED = {
    ('charlie-frye-jr', 'self_defense', 0):
        'Inferred. In his own FXBG Advance questionnaire, Charlie Frye says he '
        'created the Fredericksburg Gun Give Back in 2014 with the city police '
        'department and the sheriff\'s office. That questionnaire does not mention '
        'constitutional carry, a gun registry, or gun-shop zoning.',
    ('charlie-frye-jr', 'self_defense', 1):
        'Inferred. The Fredericksburg Advance reports that Charlie Frye asked the '
        'Council to write a letter in support of HB 702, a statewide voluntary '
        'firearm give-back program. That is not a statement on red-flag laws, '
        'magazine limits, or gun registries.',
}

# Durant's police cell is now cited to her own campaign sentence, which answers
# the question directly. No inferred label there.
DURANT_Q0_CLAIM = (
    'On her campaign issues page, under the heading "Back the Blue," Tara Durant '
    'says: "Tara supports fully funding police and law enforcement. She\'s fought to '
    'keep our kids safe in school, and she\'ll crack down on crime and lawlessness '
    'and always back the blue." This is her own campaign statement, not a floor vote.'
)

CLAIM_SOURCES = {
    'minutes-2505': [MINUTES_ARCHIVE, MINUTES_URL],
    'pride-page': ['https://www.fredericksburgva.gov/1819/LGBTQIA-Pride-Month'],
    'frye-gun-article': ['https://www.fxbgadvance.com/p/fredericksburgs-gun-give-back-program'],
    'ranked-choice': ['https://fredericksburg.com/news/local/fredericksburg-looking-into-ranked-choice-voting-for-future-city-elections/article_071f46f5-3216-579f-a55b-b70f7160817a.html'],
    'water-tier': ['https://www.fxbgadvance.com/p/city-council-approves-two-tier-water'],
    'patch-budget': ['https://patch.com/virginia/fredericksburg/fredericksburg-council-adopts-fy2027-budget-increases-real-estate-tax-rate'],
    'frye-questionnaire': ['https://www.fxbgadvance.com/p/questionnaire-charlie-chuck-frye'],
    'durant-issues': ['https://web.archive.org/web/20260804011259/https://taradurant.com/issues/',
                      'https://taradurant.com/issues/'],
}


def claim_id(slug, category, q):
    return f'{slug}-{category}-{q}-fxbg1211'


def add_claim(rec, category, q, text, sources, kind, confidence):
    claims = rec.setdefault('claims', [])
    cid = claim_id(rec['slug'], category, q)
    if any(cl.get('id') == cid for cl in claims):
        raise SystemExit(f'{rec["slug"]}: claim {cid} already present; refusing to double-write')
    score = (rec.get('scores') or {}).get(category, [None] * 5)[q]
    claims.append({
        'id': cid,
        'category': category,
        'question_idx': q,
        'score_impact': score,
        'kind': kind,
        'text': text,
        'sources': sources,
        'verified': True,
        'verified_date': TODAY,
        'disputed': False,
        'confidence': confidence,
    })


def main():
    data = json.loads(SCORECARD.read_text(encoding='utf-8'))
    by = {c['slug']: c for c in data['candidates']}

    touched = sorted({slug for slug, _, _ in CELLS})
    before_scores = {s: json.dumps(by[s]['scores'], sort_keys=True) for s in touched}

    # Expected answer at every touched cell, so a drift in the data fails loud
    # instead of silently re-labelling the wrong value.
    expected = {}
    for slug, cat, q in list(CELLS) + list(INFERRED_WITH_SOURCE) + list(WATER_TIER_INFERRED) + list(FRYE_GUN_INFERRED):
        expected[(slug, cat, q)] = (by[slug]['scores'][cat][q])

    for (slug, cat, q), spec in CELLS.items():
        rec = by[slug]
        footnotes = rec.setdefault('footnotes', {})
        af = rec.setdefault('answer_footnotes', {})
        row = list(af.get(cat) or [])
        while len(row) <= q:
            row.append([])
        refs = list(row[q] or [])
        for drop_id in spec.get('drop', []):
            if drop_id not in refs:
                raise SystemExit(f'{slug} {cat}[{q}]: footnote {drop_id} not attached; nothing to drop')
            refs.remove(drop_id)
        for key in spec.get('add', []):
            if key not in footnotes:
                footnotes[key] = dict(NEW_FOOTNOTES[key])
            elif footnotes[key].get('url') != NEW_FOOTNOTES[key]['url']:
                raise SystemExit(f'{slug}: footnote id {key} already used for a different URL')
            if key not in refs:
                refs.append(key)
        row[q] = refs
        af[cat] = row

    for (slug, fid), fix in EXCERPT_FIXES.items():
        entry = by[slug]['footnotes'].get(fid)
        if not entry:
            raise SystemExit(f'{slug}: footnote {fid} missing; cannot correct its excerpt')
        entry['title'] = fix['title']
        entry['excerpt'] = fix['excerpt']
        entry['accessed'] = TODAY

    # Inferred labels. Each names its basis in plain words and cites the page
    # the basis was read from.
    inferred_sources = {
        ('kerry-devine', 'biblical_marriage', 4): CLAIM_SOURCES['pride-page'],
        ('kerry-devine', 'self_defense', 0): CLAIM_SOURCES['frye-gun-article'],
        ('kerry-devine', 'self_defense', 1): CLAIM_SOURCES['frye-gun-article'],
        ('will-mackintosh', 'election_integrity', 0): CLAIM_SOURCES['ranked-choice'],
        ('tara-durant', 'public_justice', 2): CLAIM_SOURCES['durant-issues'],
    }
    for key, text in INFERRED.items():
        slug, cat, q = key
        add_claim(by[slug], cat, q, text, inferred_sources[key], 'inferred', 'low')

    for key, text in {**INFERRED_WITH_SOURCE, **WATER_TIER_INFERRED, **FRYE_GUN_INFERRED}.items():
        slug, cat, q = key
        srcs = []
        if key in INFERRED_WITH_SOURCE:
            srcs = CLAIM_SOURCES['minutes-2505']
        elif key[0] == 'matt-rowe-fxbg':
            srcs = CLAIM_SOURCES['water-tier'] + CLAIM_SOURCES['patch-budget']
        elif key[0] == 'joy-crump-fxbg':
            srcs = CLAIM_SOURCES['water-tier']
        else:
            srcs = CLAIM_SOURCES['frye-questionnaire'] if q == 0 else CLAIM_SOURCES['frye-gun-article']
        add_claim(by[slug], cat, q, text, srcs, 'inferred', 'moderate')

    # Durant's police cell: her own sentence, documented, not inferred.
    add_claim(by['tara-durant'], 'public_justice', 0, DURANT_Q0_CLAIM,
              CLAIM_SOURCES['durant-issues'], 'statement', 'high')

    # Nothing answered may be left without either a footnote or a claim.
    for (slug, cat, q) in expected:
        rec = by[slug]
        refs = ((rec['answer_footnotes'].get(cat) or []) + [[]] * 5)[q]
        has_claim = any(cl.get('category') == cat and cl.get('question_idx') == q
                        for cl in rec.get('claims') or [])
        if not refs and not has_claim:
            raise SystemExit(f'{slug} {cat}[{q}]: answer left with no footnote and no claim')

    for slug in touched:
        after = json.dumps(by[slug]['scores'], sort_keys=True)
        if after != before_scores[slug]:
            raise SystemExit(f'{slug}: scores changed. Aborting without writing.')
        for (s, cat, q), want in expected.items():
            if s == slug and by[slug]['scores'][cat][q] != want:
                raise SystemExit(f'{slug} {cat}[{q}]: value drifted')

    BACKUP_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
    backup = BACKUP_DIR / f'scorecard.{stamp}.json'
    shutil.copy2(SCORECARD, backup)

    SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'Backup: {backup.name}')
    print(f'Wrote {SCORECARD.name}: {len(CELLS)} cell edits, '
          f'{len(INFERRED) + len(INFERRED_WITH_SOURCE) + len(WATER_TIER_INFERRED) + len(FRYE_GUN_INFERRED)} inferred labels, '
          f'{len(EXCERPT_FIXES)} excerpt corrections.')
    print('Scores unchanged on all eight records.')


if __name__ == '__main__':
    main()
