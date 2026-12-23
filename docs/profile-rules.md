# RESOLUTE Citizen: rules for creating and editing people
Written 2026-12-23 by Rush on the Principal's order (Telegram 1009): make sure Max tracks page parameters and any new rules for creating or editing people. Pipeline owner: Max. This is an index plus the rules that were not written down anywhere. Where a linked file covers a topic, that file wins.

## Where each rule lives (repo usmcmin-com, read from origin/main)
| Topic | File |
|---|---|
| 13 categories, 10 per level, weights (locked by the Principal 2026-12-06) | RUBRIC-LOCK.md, enforced by test-rubric-lock.py |
| What counts as evidence | docs/scorecard-evidence-policy-2026-08-16.md |
| Record fields, status words, one record per person | DATABASE-LAYOUT.md section 2 |
| Build order, orphan prune, commit modes | MAINTENANCE.md sections 2, 4, 6 |
| Add, change level, reelect | shared-memory/context/scorecard-person-lifecycle-2026-12-03.md |
| Desk cell or status fixes | skill scorecard-cell-update |
| Deploy | DEPLOY-DOCTRINE.md |

## New: birth, age and family (live 2026-12-23, commits ba72b7dfc62 and 4d8e637f48f)
Status: the Principal asked on 2026-12-18 for birthdate, age and family details that are "public, available and verifiable". Option A took effect by default on 2026-12-22. He was told children appear as a count only and has not objected; he can overrule it.
1. Store under `profile.bio`, never in the old free-text `profile.family`:
   `{"born": {"value": "YYYY-MM-DD" or "YYYY", "source": url, "checked": "YYYY-MM-DD"}, "died": "YYYY-MM-DD" (optional), "family": {"value": text, "source": url, "checked": "YYYY-MM-DD"}}`
2. No source URL, no line. Unknown stays blank. Year-only stays year-only; never guess a day.
3. Never store or type an age. The page works it out in the reader's browser.
4. Family line: spouse if the official source names them, and the NUMBER of children. No children's names, ages, schools or photos. Say "three children", not "three daughters".
5. Sources by level:
   - Federal: congress-legislators data matched on Bioguide ID, linked to the official congressional biography.
   - State: official state source only. OpenStates and Wikidata agreeing is not enough (that was option B, not chosen). Skip dates the source marks uncertain. Confirm chamber and district, not name alone.
   - Local: official bio, one person at a time. Many will stay blank.
6. Bio fields are never evidence and never change a score.

## Creating a person
1. Web-verify the person, office and status first. Cite the URL.
2. Search by name AND slug across all statuses. One person, one record; a new race extends the old record.
3. Unknown scores are null. Out-of-level cells are "N/A", copied from a valid record of the same level.
4. Federal: set `profile.bioguide` when it exists. Its absence is why five sitting members had no birthdate on 2026-12-23.
5. Add `profile.bio` in the same pass if an official source is open in front of you.
6. Build in the MAINTENANCE.md order, run the repo tests and `bin/profile-bio-check.py`, push, then check the live page. "Live" means seen on usmcmin.com.

## Editing a person
1. Scores go through refine-records.py or the desk inbox, never by hand. Score changes to well-known named figures are supervised (MAINTENANCE.md section 6).
2. Work from a fresh origin/main.
3. Changing level means office, level, district, jurisdiction, N/A cells and claims together.
4. After any bulk edit, confirm that scores did not move unless they were meant to.

## Dates
- Members-elect: after the January 2027 swearing-in, add Bioguide IDs, then birthdates, then update status.

## Check
`python3 bin/profile-bio-check.py data/scorecard.json`: read-only, exit 1 on a violation.
