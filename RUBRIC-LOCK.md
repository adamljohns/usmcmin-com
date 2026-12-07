# RESOLUTE Citizen rubric: locked shape

**Locked by the Principal, Adam Johns, on 2026-12-06 at 21:52 ET (Telegram 10642):**
"Yeah your 10 category breakdown is excellent. Let's make it so going forward and ensure we don't
forget. Lock it in!"

## The rule

There are **13 categories** in total. **No official is graded on all 13.** Every official is graded on
exactly **10**, chosen by the level of the office, because each level is graded only on what its office
can actually decide.

| Category | Federal | State | Local |
|---|:-:|:-:|:-:|
| Sanctity of Life | yes | yes | yes |
| Biblical Marriage | yes | yes | yes |
| Family & Child Sovereignty | yes | yes | yes |
| Christian Liberty | yes | yes | yes |
| Economic Stewardship | yes | yes | yes |
| Election Integrity | yes | yes | yes |
| Self-Defense & 2A | yes | yes | yes |
| Border & Immigration | yes | yes | yes |
| Foreign Policy Restraint | yes | | |
| Industry Capture & Sovereignty | yes | | |
| Public Justice & Law/Order | | yes | yes |
| Refuse Federal Overreach | | yes | |
| Refuse State Overreach | | | yes |

- **Weighting.** Federal: 60 God First / 40 America First. State: 70 God First / 30 State First.
  Local: 70 God First / 30 Local First.
- **Size.** Each category is 5 questions at 2 points. 10 categories make a 100-point rubric.
- **Names.** A shared category may carry a level-specific label on state and local pages (for example
  Border & Immigration shows as state or local enforcement cooperation). It is still the same category.

## How it is enforced

`test-rubric-lock.py` reads `data/scorecard.json` and fails if the categories, the ten per level, or the
weightings stop matching this table. It runs with the other repo tests before every push.

## Changing it

Only the Principal changes this shape. A change needs his dated order quoted in this file, then the
table above, `test-rubric-lock.py` and `meta.rubrics` in the data changed together through the scoring
pipeline. Never edit the test to make a failing build pass.

## Known loose end on the day of the lock

Per-question `applicable_at` flags in the data still mark a few Foreign Policy Restraint and Industry
Capture questions as applicable below the federal level, and 32 claims are filed under five retired
category names (`life`, `immigration`, `marriage`, `education`, `america_first`). Neither changes which
ten categories a level is graded on. Both are for the scoring pipeline to tidy.
