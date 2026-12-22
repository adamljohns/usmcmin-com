# Officials refresh, December 22, 2026

Brings the scorecard up to date after the November 3, 2026 election. No answer,
footnote or grade was changed on any record; the apply script stops if one would be.

| What | Records |
|---|---|
| Re-elected state legislators closed out, next election date set | 4,522 |
| U.S. House members marked re-elected | 291 |
| Legislators leaving in January, with their elected successor named | 930 |
| Legislators whose term is over, moved to former | 461 |
| State senators whose seat was not up in 2026: next date corrected | 635 |
| Pennsylvania House district numbers corrected | 188 |
| Governors and other statewide offices | 136 |
| Legislators elected to another seat, moving in January | 101 |
| Virginia local offices given a next election date (sheriffs, Commonwealth's attorneys, Spotsylvania School Board) | 139 |
| Portraits removed because the picture was another official | 68 |
| U.S. senators whose next election date was wrong | 55 |
| Legislators now sitting in a different seat | 34 |
| Pages added, not scored (statewide 39, state senators 47, Louisiana U.S. House 2) | 88 |
| Duplicate governor pages merged (Idaho, Maine) | 2 |

Some records appear in more than one row.

**Files.** `officials-refresh-2026-12-22.json` lists every change with the old value,
the new value and the source. `officials-refresh-2026-12-22-merges.json` holds the two
merges. `scripts/officials-refresh-2026-12-22.py` applies the list and can be run again
safely. To undo a change, use the `was` value.

**Sources.** State legislative and statewide results: MultiState state result pages,
checked against a second published source. Rosters: Open States, December 21, 2026.
Congress: unitedstates/congress-legislators, December 17, 2026. U.S. House winners and
the Louisiana runoffs of December 12: callthemap.com, which carries the official counts.
Virginia local terms: Va. Code § 24.2-217 and the term ends already in the records.

**Not settled, left alone.** Texas House 61 (seven votes apart, recount), Texas House 93
(special election February 2, 2027), Georgia House 151 (December 1 runoff result not
found), Connecticut House 48 (52 votes apart, recount).

**Not included.** 416 representatives already in office and 979 members who start in
January have no page yet. They are listed under `add_later`. Adding them needs room in
`data/scorecard.json`, which is close to its size limit.
