# Hand-off: the scorecard data is split (branch `duet/scorecard-split`)

For Max, from Claude Duet, December 23, 2026. Built on main at `f8b4e01e`. Nothing is on main and nothing is merged.

## 1. What this is, in short

- In git, `data/scorecard.json` is replaced by a folder, `data/scorecard/`: one file per state plus `_head.json`. 54 files, the largest is Virginia at 6.6 MB.
- `scorecard_store.py` is the one shared helper that loads and saves it.
- The deploy job joins the folder back into `data/scorecard.json` before it publishes. The published file is the same, byte for byte.
- No record, score, rating, rubric or name changed. All 10,046 records are there in the same order. The empty placeholder records are still in.
- **On the Mac, the scripts in this repo need no edit after they pull main.** What can need an edit is anything kept outside this repo that opens `data/scorecard.json` itself (section 6).

### The size limits, corrected

- GitHub refuses a file over **100 MiB, which is 104,857,600 bytes** (not 100,000,000). It warns from 50 MiB. [GitHub's page](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)
- The 97,500,000 stop was our own, in `scripts/officials-refresh-2026-12-22.py`. The file was 12,341 bytes over our stop and about 7.3 million bytes under GitHub's limit.
- So nothing was about to break today. It still had to be fixed: the file grew 1.2 million bytes in the last two days.

## 2. The design, and why

**The master is a folder, one file per state.** `_head.json` holds `meta`, `categories` and the order of the records. `va.json`, `tx.json` and so on hold the records, in the same indented format as before.

- **It can't reach the limit.** A state file that would pass 20 MB is continued in `va.2.json` by itself. The helper refuses to write any file over 50 MB.
- **One state's edit touches one file.** Diffs are readable, and two jobs that edit different states rarely collide now. They still can on `_head.json`, when both add people.
- **The five pages needed nothing for their data**, because the public files are unchanged.

**Do the files in `data/states/` already carry the same records? Yes, but they can't be the master.** All 10,046 are there with the same values. They also carry a built `office_tier` on every record, they have lost the original order, and they lack `categories` and most of `meta`. `build-data.py` rewrites them every run. Using them as the source would mix built and real data, so I kept them as they are.

**Minifying the file instead** would have taken it to 69.8 MB. That only buys time, and it makes every diff unreadable.

### Two things in the task that turned out different

- **None of the five pages downloads `data/scorecard.json`.** `citizen`, `compare`, `find-my-reps` and `stats` read the small built files.
- **Two of the five did need a small edit.** `changelog.html` lists GitHub's commits to `data/scorecard.json`, so it would have stopped at the day of the switch. It now lists the folder's commits, then carries on with the old file's history. `stats.html` linked to the old file on GitHub and now links to the folder.

## 3. Using it

```
import scorecard_store
sc = scorecard_store.load()      # same shape as always
scorecard_store.save(sc)         # writes only the state files that changed
```

```
python3 scorecard_store.py check       # is the master sound?
python3 scorecard_store.py join        # make data/scorecard.json on this machine
python3 scorecard_store.py split       # fold an edited data/scorecard.json back in
python3 scorecard_store.py run X.py    # join, run an old script, fold its result in
python3 scorecard_store.py sha         # the checksum `shasum data/scorecard.json` used to give
python3 scorecard_store.py discard     # set a joined file's edits aside in data/.backups/
```

`data/scorecard.json` is ignored by git, so `git add -A` can't bring it back.

## 4. Test results

Run on this branch in a cloud Linux machine, Python 3.13. `test-scorecard-store.py` also passed on Python 3.9, the version in `/usr/bin` on the Mac.

| What was checked | Result |
|---|---|
| 10,046 records, same order, same values, `meta`, `categories` | Pass |
| Joined file against main's `scorecard.json` | Identical, 97,512,341 bytes, SHA-256 `234ab23c…ce0a80` |
| `notes` stripped from what is published | Pass: on 10,046 records before, on 0 after |
| Published `scorecard.json`, new way against old way | Identical, byte for byte |
| No file in git over 50 MB | Pass: the largest is a 17.0 MB video |
| The deploy job's own commands, run into a local folder instead of R2 | Pass: `data/scorecard/` is not copied, the delete guard and its self-test ran |
| The five pages from that built site, in a real Chromium at phone width | Pass: all load their data, no script errors. GitHub's answers to `changelog.html` were simulated |
| Full build (nine build scripts), old against new | Same output in every page and data file, apart from timestamps |
| 14 converted scripts run side by side, old against new | Same output, apart from timestamps and paths |
| All 17 older test scripts | Pass, 17 of 17 |

**`scripts/test-relevel-record.py` failed on main before this work** (23 of 31 checks). `apply-tier-applicability.py` imports `tier_classify`, and a script in `scripts/` couldn't find it, so `relevel-record.py` itself should also have been failing on main. Both work on this branch: 31 of 31.

**Not run:**
- a real deploy to R2
- anything on the Mac, including the grind with its local models
- the converted scripts that fetch from the internet (`enrich-phones.py`, `fetch-photos.py`, the LegiScan pair and similar). Only their load and save lines changed.

To run the proof yourself: `python3 test-scorecard-store.py --against origin/main` (before the switch).

## 5. The switch

Pick a quiet half hour. I rehearsed these exact commands on a private copy where main had moved and its data had changed since the branch was built, and they worked.

**1. Pause every job on the Mac that writes the scorecard** (section 6). The switch still fails safely if you miss one, but you may have to start again.

**2. Run this in a clean worktree:**

```
cd ~/.openclaw/workspace/usmcmin-com
git fetch origin
git worktree add -b switch/scorecard-split /tmp/scorecard-switch origin/main
cd /tmp/scorecard-switch
git show origin/main:data/scorecard.json > /tmp/main-scorecard.json
git merge --no-commit --no-ff origin/duet/scorecard-split
```

If main's data changed since `f8b4e01e`, git reports one conflict, "modify/delete" on `data/scorecard.json`. That is expected. The next commands rebuild the folder from main's newest data:

```
git rm -q -f --ignore-unmatch data/scorecard.json
python3 scorecard_store.py split --from /tmp/main-scorecard.json
git rm -q -f PUBLISH-FOR-MAX.md
git status --short | grep -E '^(U.|.U|AA|DD)'
```

The last line must print nothing. If it names another file, that script changed on main too: fix it by hand, keeping `scorecard_store.load()` and `save()`.

**3. Prove it on the newest data, then publish:**

```
git add -A
python3 test-scorecard-store.py --against /tmp/main-scorecard.json
for t in test-*.py scripts/test-relevel-record.py; do python3 $t >/tmp/t.log 2>&1 && echo "ok   $t" || echo "FAIL $t"; done
git commit -m "Scorecard master split into one file per state"
git push origin HEAD:main
```

If the push is rejected, main moved. Remove the worktree and the branch, then start again from step 2:

```
cd ~/.openclaw/workspace/usmcmin-com
git worktree remove --force /tmp/scorecard-switch
git branch -D switch/scorecard-split
```

**4. After the deploy:** check that the Action is green and that `https://usmcmin.com/data/scorecard.json`, `/stats.html` and `/changelog.html` open. `https://usmcmin.com/data/scorecard/va.json` must give a 404, because that folder carries the staff notes.

**5. Bring every checkout on the Mac to the new main** before you restart its job, then run `python3 scorecard_store.py check` in each.

`git rm PUBLISH-FOR-MAX.md` is in the list because the deploy publishes everything at the repo root.

### What happens if an old job writes the old file afterwards

I tried each of these on the private copy:

- **It hasn't pulled, and commits the old file:** its rebase stops with a conflict and its push is rejected. Main is untouched. Reset that checkout to `origin/main` and run the job again.
- **It has pulled, and opens the old file:** it stops with "No such file". Nothing is lost.
- **It forces the old file back into git:** `check` fails, so the deploy stops before anything reaches R2. This blocks every publish on the site until someone moves the edits over and removes the file. I chose that over publishing without those edits.
- **It edits a joined file on the machine:** the next build folds the edit in. If the folder changed too, the helper stops and says so rather than guess.

## 6. What must change on the day of the switch

### In this repo: already done on the branch

- `.github/workflows/deploy-r2.yml`: one new step, "Put scorecard.json together", before the strip step, and two more excludes. Every guard is still there and the limit is still 50 deletes.
- `strip_staff_fields.py`: also strips `notes` from the new folder, as a second lock.
- The scripts in section 8.

### On the Mac: I can't see it, so these need your eyes

These names come from the repo's own files. I don't know which are still loaded.

| Job or place | What to do |
|---|---|
| `com.moop.scorecard-refine-local`, `~/.openclaw/bin/scorecard-refine-local.sh` | Pause for the switch. Should need no edit: the repo's copy of it only calls converted scripts. Confirm the Mac's copy matches |
| The officials "sprint round" lane | Pause. Its change files look like the ones `officials-refresh-2026-12-22.py --plan` applies, and that script is converted. If it uses its own script outside the repo, that script must change |
| `com.moop.scorecard-sweep`, `~/Scripts/scorecard-sweep-rounds.sh` | Check whether it opens `data/scorecard.json` itself or only runs `weekly-election-sweep.py` (converted) |
| `com.moop.scorecard-qa` | Same check. The repo's `qa-verify-candidates.py` and `test-scorecard-invariants.py` are converted |
| `com.moop.resolute-digests` | Runs `build-resolute-digests.py` (converted). It reads `origin/main`, so its checkout must be on the new main |
| Full review, `~/worktrees/scorecard-full-review` | It sits on branch `feat/scorecard-full-review`, with its own old copy of the data. Merge main into it, or it will go on reviewing frozen data without an error |
| The job set for January 3, `scripts/congress-handover-2027.py` | Converted, and its preview gives the same 599 actions as before. Its checkout must be on the new main |
| `com.moop.fleet-dashboard`, `~/Scripts/fleet-dashboard-refresh.sh`, `com.moop.fxbg-civic-rounds` | Check whether they read the scorecard |
| `~/usmcmin-com-fleet-publisher` and any other checkout of this repo | Pull the new main |

This finds anything else. Run it on the Mac:

```
grep -rlE "scorecard\.json" ~/Scripts ~/.openclaw/bin ~/.openclaw/workspace ~/Library/LaunchAgents ~/worktrees \
  --include='*.sh' --include='*.py' --include='*.js' --include='*.plist' --exclude-dir=node_modules --exclude-dir=.git \
  | grep -vE "/(usmcmin-com|worktrees)[^/]*/(enrich|add|apply|fix|flag)-"
```

For each script outside the repo, use one of these:
- **It reads or writes the data:** change its load and save lines as in section 3, with the repo on its path (`sys.path.insert(0, "<repo>")`).
- **It runs `git show origin/main:data/scorecard.json`:** use `scorecard_store.load_ref("origin/main")`.
- **It is a one-time script:** run it through `python3 scorecard_store.py run`.
- **It runs `git add data/scorecard.json`:** make that `git add data`. Git now refuses the old path.

Also check jobs in the `.org` repo or elsewhere that download `https://usmcmin.com/data/scorecard.json`. That address still works. A link to the file on GitHub does not.

## 7. How to undo it

The converted scripts and the deploy job also work with the single file, so an undo only moves the data back, with every edit made since. I rehearsed this too. In a clean worktree on the newest main:

```
python3 scorecard_store.py join
git rm -r -q data/scorecard
sed -i.bak '/^\/data\/scorecard\.json$/d' .gitignore && rm .gitignore.bak
git add .gitignore data/scorecard.json
python3 scorecard_store.py check
git commit -m "Scorecard master back to one file"
git push origin HEAD:main
```

**This works only while the joined file is under 104,857,600 bytes.** After that GitHub refuses it and there is no way back to one file.

## 8. Scripts

**Converted to the helper:** every script in the build chain, the scripts that the docs and jobs use, the tests, and the reusable ones in the `AGENTS.md` catalog.

`add-state-batch.py`, `apply-aipac-adjustments.py`, `apply-aipac-full.py`, `apply-china-adjustments.py`, `apply-claims.py`, `apply-foreign-lobby-to-category.py`, `apply-soros-adjustments.py`, `apply-soros-v2.py`, `apply-tier-applicability.py`, `audit-photos.py`, `build-category-pages.py`, `build-coverage.py`, `build-data.py`, `build-national-map.py`, `build-resolute-digests.py`, `build-search-index.py`, `build-stats.py`, `commit_refinement.py`, `election-results-ingest.py`, `enrich-elections.py`, `enrich-federal-social-local.py`, `enrich-from-openstates.py`, `enrich-phones.py`, `enrich-profiles.py`, `enrich-state-leadership.py`, `extract-claims.py`, `fetch-bioguide-photos.py`, `fetch-photos.py`, `fix-duplicates-and-typo.py`, `generate-profiles.py`, `generate-races.py`, `legiscan-harvest.py`, `legiscan-rollcall-engine.py`, `local-politician-extract.py`, `match-bioguide.py`, `merge-duplicate-records.py`, `populate-footnotes.py`, `qa-verify-candidates.py`, `refine-records.py`, `scripts/apply-contributions.py`, `scripts/congress-handover-2027.py`, `scripts/full-review/apply.py`, `scripts/full-review/build_patch.py`, `scripts/full-review/fetch.py`, `scripts/full-review/fr_lib.py`, `scripts/full-review/round.sh`, `scripts/full-review/select_batch.py`, `scripts/officials-refresh-2026-12-22.py`, `scripts/relevel-record.py`, `scripts/test-relevel-record.py`, `seed-state-assemblies.py`, `select-scorecard-batch.py`, `strip_staff_fields.py`, `submit-scorecard-update.py`, `test-four-grades-fix.py`, `test-one-office-tier.py`, `test-public-notes.py`, `test-rubric-lock.py`, `test-scorecard-invariants.py`, `weekly-election-sweep.py`.

**Not converted: 1,048 older scripts that open `data/scorecard.json` themselves.** Nearly all are finished one-time batches. I left them alone, as you asked. The full list is at the end. Any of them still runs through `python3 scorecard_store.py run <script>`.

`test-select-scorecard-batch.py` and `test-strip-staff-fields.py` still name the single file on purpose. They build small test folders of their own.

I also updated the docs that told people to edit the single file: `AGENTS.md`, `CLAUDE.md`, `DATABASE-LAYOUT.md`, `MAINTENANCE.md`, `DEPLOY-DOCTRINE.md` (a short rule 3c), `USER-GUIDE.md`, `CONTRIBUTING-PER-STATE.md`, `RUBRIC-LOCK.md` and the full-review how-to.

## 9. What I wasn't sure of

- **Which Mac jobs are live.** Section 6 is a list of names found in the repo, not a list of what runs.
- **Whether a forced-in old file should stop every publish.** It does now. To make it a warning instead, change the `tracked` test in `check()`. Then the old file's edits would be left off the site.
- **Time.** A save takes a few seconds more than before. It compares every file and writes only those that changed.
- **`meta.last_updated`** changes daily, so `_head.json` changes on the first build each day.

**For Adam to decide, later and separately:**
- **The empty placeholder records.** They are still in. Dropping them is no longer needed for space. 762 records have no yes or no answer yet, and many of those are real officials who are simply not graded, so someone has to say which count as empty.
- **The new legislators left out for lack of room.** `python3 scripts/officials-refresh-2026-12-22.py --with-seated-house` now offers 372 more people already in office. That was a dry run. Nothing was added.

---

# Second section: a plan for `docs/data/churches.json` (bible-reading-plan-bot)

A plan only. I read that repo at `768236b` and changed nothing in it.

## Where it stands

- The file is **91,997,455 bytes** with 33,532 churches. GitHub's limit is 104,857,600, so about 12.9 million bytes are left.
- It grew about 1.7 million bytes in two weeks, and 1.2 million of that came in the last two days. At the two-week pace it has over three months. At the pace of the last two days it has about three weeks.
- Minifying would take it to 75.3 MB. Same answer as before: it only buys time.

## Can the state files already there be the master?

No. `docs/data/churches/by-state/` holds 33,498 of the 33,532 churches. 34 are missing, and 166 have a different `name` from the master. I didn't look into why. They are built files, and pages read them, so leave them as they are. The 34 and the 166 are worth a look on their own.

## The same cure, with four differences

Keep the master as `data/churches-master/` in git: `_head.json` plus one file per state, continued by itself above 20 MB. Virginia would be about 16 MB and Texas about 8 MB. Join it into `docs/data/churches.json` at publish time. Put the folder **outside `docs/`**, so the sync can't publish it.

1. **The Mac publishes `.org`, not GitHub.** The workflow is switched off. The join step has to go into `~/Scripts/usmcmin-org-publish.sh`, right after it resets its worktree and before its other gates. Put the same step in `deploy-r2.yml`, as that file's own note asks. If the join fails, the script must stop before the sync, or the sync would delete the live file.
2. **The helper is needed in two languages.** 144 scripts name the file, and the live ones are both Node and Python. Write `scripts/lib/church-store.js` and `scripts/church_store.py`, with one test that has each read what the other wrote and compares the bytes. The file already comes back byte for byte from both languages today (two-space indent, plain characters, newline at the end).
3. **The order needs a list of ids.** Scorecard records sit in 545 runs of the same state. Churches are mixed, with 24,666 runs. Store `_order.json` with one id per line, about 1 MB, and append new churches at the end. All 33,532 ids are unique. 1,059 churches have no state and go in `_other.json`.
4. **Keys come after the list.** `directory_version`, `directory_changelog`, `total_churches` and others follow `churches` in the file. The head must record that order to stay byte for byte. The helper should also set `total_churches` from the real count, since `CLAUDE.md` rule 9 requires them to match.

## Two pages download the whole file

`directory-overview.html` and `moop-attended.html` fetch all 92 MB. They will keep working, because the published file stays. Moving them to `churches-index-slim.json` (12 MB) or the state files would make them far quicker on a phone. That can be done before or after.

## Order of work

1. Build both helpers and the two-language test on a branch. Split, join, and compare bytes with main.
2. Convert the writers that run on a schedule first: `scripts/pastor-refine-local.sh` and `pastor-autopilot.sh` (both have the path inside the shell script), `directory-grind-session.sh`, `scripts/lib/grind-lanes.js`, `apply-full-review-patch.js`, `full-review-build-patch.js`, `merge-enrichment-patches.js`, `merge-duplicate-churches.js` and the `prune-churches` skill.
3. `scripts/lib/format-preserving-write.js` is the shortcut: about 20 scripts already load and save through it. Make it call the new helper, and most of those need no edit of their own. Its comment says the file is written with escaped characters and no final newline. That is out of date.
4. Then the readers: `generate-church-pages.js`, the two shard builders, the index, map, network, drift and sitemap builders.
5. Change the `git add docs/data/churches.json` lines in the shell scripts, and the conflict handling in `pastor-refine-local.sh`, which expects one file.
6. Leave finished one-time scripts alone, with a `run` wrapper like this one.
7. Switch in the same way as section 5, with the autopilot, the grind and the publisher paused. The autopilot commits about every 20 minutes, so pause it first.

## What I couldn't check

`~/Scripts/usmcmin-org-publish.sh` and the scheduled jobs are on the Mac and not in the repo.

---

# Appendix: the 1,048 scripts not converted

**enrich (907):** enrich-batch-1.py, enrich-batch-10.py, enrich-batch-100.py, enrich-batch-101.py, enrich-batch-102.py, enrich-batch-103.py, enrich-batch-104.py, enrich-batch-105.py, enrich-batch-106.py, enrich-batch-107.py, enrich-batch-108.py, enrich-batch-109.py, enrich-batch-11.py, enrich-batch-110.py, enrich-batch-111.py, enrich-batch-112.py, enrich-batch-113.py, enrich-batch-114.py, enrich-batch-115.py, enrich-batch-116.py, enrich-batch-117.py, enrich-batch-118.py, enrich-batch-119.py, enrich-batch-12.py, enrich-batch-120.py, enrich-batch-121.py, enrich-batch-122.py, enrich-batch-123.py, enrich-batch-124.py, enrich-batch-125.py, enrich-batch-126.py, enrich-batch-127.py, enrich-batch-128.py, enrich-batch-129.py, enrich-batch-13.py, enrich-batch-130.py, enrich-batch-131.py, enrich-batch-132.py, enrich-batch-133.py, enrich-batch-134.py, enrich-batch-135.py, enrich-batch-136.py, enrich-batch-137.py, enrich-batch-138.py, enrich-batch-139.py, enrich-batch-14.py, enrich-batch-140.py, enrich-batch-141.py, enrich-batch-142.py, enrich-batch-143.py, enrich-batch-144.py, enrich-batch-145.py, enrich-batch-146.py, enrich-batch-147.py, enrich-batch-148.py, enrich-batch-149.py, enrich-batch-15.py, enrich-batch-150.py, enrich-batch-151.py, enrich-batch-152.py, enrich-batch-153.py, enrich-batch-154.py, enrich-batch-155.py, enrich-batch-156.py, enrich-batch-157.py, enrich-batch-158.py, enrich-batch-159.py, enrich-batch-16.py, enrich-batch-160.py, enrich-batch-161.py, enrich-batch-162.py, enrich-batch-163.py, enrich-batch-164.py, enrich-batch-165.py, enrich-batch-166.py, enrich-batch-167.py, enrich-batch-168.py, enrich-batch-169.py, enrich-batch-17.py, enrich-batch-170.py, enrich-batch-171.py, enrich-batch-172.py, enrich-batch-173.py, enrich-batch-174.py, enrich-batch-175.py, enrich-batch-176.py, enrich-batch-177.py, enrich-batch-178.py, enrich-batch-179.py, enrich-batch-18.py, enrich-batch-180.py, enrich-batch-181.py, enrich-batch-182.py, enrich-batch-183.py, enrich-batch-184.py, enrich-batch-185.py, enrich-batch-186.py, enrich-batch-187.py, enrich-batch-188.py, enrich-batch-189.py, enrich-batch-19.py, enrich-batch-190.py, enrich-batch-191.py, enrich-batch-192.py, enrich-batch-193.py, enrich-batch-194.py, enrich-batch-195.py, enrich-batch-196.py, enrich-batch-197.py, enrich-batch-198.py, enrich-batch-199.py, enrich-batch-2.py, enrich-batch-20.py, enrich-batch-200.py, enrich-batch-201.py, enrich-batch-202.py, enrich-batch-203.py, enrich-batch-204.py, enrich-batch-205.py, enrich-batch-206.py, enrich-batch-207.py, enrich-batch-208.py, enrich-batch-209.py, enrich-batch-21.py, enrich-batch-210.py, enrich-batch-211.py, enrich-batch-212.py, enrich-batch-213.py, enrich-batch-214.py, enrich-batch-215.py, enrich-batch-216.py, enrich-batch-217.py, enrich-batch-218.py, enrich-batch-219.py, enrich-batch-22.py, enrich-batch-220.py, enrich-batch-221.py, enrich-batch-222.py, enrich-batch-223.py, enrich-batch-224.py, enrich-batch-225.py, enrich-batch-226.py, enrich-batch-227.py, enrich-batch-228.py, enrich-batch-229.py, enrich-batch-23.py, enrich-batch-230.py, enrich-batch-231.py, enrich-batch-232.py, enrich-batch-233.py, enrich-batch-234.py, enrich-batch-235.py, enrich-batch-236.py, enrich-batch-237.py, enrich-batch-238.py, enrich-batch-239.py, enrich-batch-24.py, enrich-batch-240.py, enrich-batch-241.py, enrich-batch-242.py, enrich-batch-243.py, enrich-batch-244.py, enrich-batch-245.py, enrich-batch-246.py, enrich-batch-247.py, enrich-batch-248.py, enrich-batch-249.py, enrich-batch-25.py, enrich-batch-250.py, enrich-batch-251.py, enrich-batch-252.py, enrich-batch-253.py, enrich-batch-254.py, enrich-batch-255.py, enrich-batch-256.py, enrich-batch-257.py, enrich-batch-258.py, enrich-batch-259.py, enrich-batch-26.py, enrich-batch-260.py, enrich-batch-261.py, enrich-batch-262.py, enrich-batch-263.py, enrich-batch-264.py, enrich-batch-265.py, enrich-batch-266.py, enrich-batch-267.py, enrich-batch-268.py, enrich-batch-269.py, enrich-batch-27.py, enrich-batch-270.py, enrich-batch-271.py, enrich-batch-272.py, enrich-batch-273.py, enrich-batch-274.py, enrich-batch-275.py, enrich-batch-276.py, enrich-batch-277.py, enrich-batch-278.py, enrich-batch-279.py, enrich-batch-28.py, enrich-batch-280.py, enrich-batch-281.py, enrich-batch-282.py, enrich-batch-283.py, enrich-batch-284.py, enrich-batch-285.py, enrich-batch-286.py, enrich-batch-287.py, enrich-batch-288.py, enrich-batch-289.py, enrich-batch-29.py, enrich-batch-290.py, enrich-batch-291.py, enrich-batch-292.py, enrich-batch-293.py, enrich-batch-294.py, enrich-batch-295.py, enrich-batch-296.py, enrich-batch-297.py, enrich-batch-298.py, enrich-batch-299.py, enrich-batch-3.py, enrich-batch-30.py, enrich-batch-300.py, enrich-batch-301.py, enrich-batch-302.py, enrich-batch-303.py, enrich-batch-304.py, enrich-batch-305.py, enrich-batch-306.py, enrich-batch-307.py, enrich-batch-308.py, enrich-batch-309.py, enrich-batch-31.py, enrich-batch-310.py, enrich-batch-311.py, enrich-batch-312.py, enrich-batch-313.py, enrich-batch-314.py, enrich-batch-315.py, enrich-batch-316.py, enrich-batch-317.py, enrich-batch-318.py, enrich-batch-319.py, enrich-batch-32.py, enrich-batch-320.py, enrich-batch-321.py, enrich-batch-322.py, enrich-batch-323.py, enrich-batch-324.py, enrich-batch-325.py, enrich-batch-326.py, enrich-batch-327.py, enrich-batch-328.py, enrich-batch-329.py, enrich-batch-33.py, enrich-batch-330.py, enrich-batch-331.py, enrich-batch-332.py, enrich-batch-333.py, enrich-batch-334.py, enrich-batch-335.py, enrich-batch-336.py, enrich-batch-337.py, enrich-batch-338.py, enrich-batch-339.py, enrich-batch-34.py, enrich-batch-340.py, enrich-batch-341.py, enrich-batch-342.py, enrich-batch-343.py, enrich-batch-344.py, enrich-batch-345.py, enrich-batch-346.py, enrich-batch-347.py, enrich-batch-348.py, enrich-batch-349.py, enrich-batch-35.py, enrich-batch-350.py, enrich-batch-351.py, enrich-batch-352.py, enrich-batch-353.py, enrich-batch-354.py, enrich-batch-355.py, enrich-batch-356.py, enrich-batch-357.py, enrich-batch-358.py, enrich-batch-359.py, enrich-batch-36.py, enrich-batch-360.py, enrich-batch-361.py, enrich-batch-362.py, enrich-batch-363.py, enrich-batch-364.py, enrich-batch-365.py, enrich-batch-366.py, enrich-batch-367.py, enrich-batch-368.py, enrich-batch-369.py, enrich-batch-37.py, enrich-batch-370.py, enrich-batch-371.py, enrich-batch-372.py, enrich-batch-373.py, enrich-batch-374.py, enrich-batch-375.py, enrich-batch-376.py, enrich-batch-377.py, enrich-batch-378.py, enrich-batch-379.py, enrich-batch-38.py, enrich-batch-380.py, enrich-batch-381.py, enrich-batch-382.py, enrich-batch-383.py, enrich-batch-384.py, enrich-batch-385.py, enrich-batch-386.py, enrich-batch-387.py, enrich-batch-388.py, enrich-batch-389.py, enrich-batch-39.py, enrich-batch-390.py, enrich-batch-391.py, enrich-batch-392.py, enrich-batch-393.py, enrich-batch-394.py, enrich-batch-395.py, enrich-batch-396.py, enrich-batch-397.py, enrich-batch-398.py, enrich-batch-399.py, enrich-batch-4.py, enrich-batch-40.py, enrich-batch-400.py, enrich-batch-401.py, enrich-batch-402.py, enrich-batch-403.py, enrich-batch-404.py, enrich-batch-405.py, enrich-batch-406.py, enrich-batch-407.py, enrich-batch-408.py, enrich-batch-409.py, enrich-batch-41.py, enrich-batch-410.py, enrich-batch-411.py, enrich-batch-412.py, enrich-batch-413.py, enrich-batch-414.py, enrich-batch-415.py, enrich-batch-416.py, enrich-batch-417.py, enrich-batch-418.py, enrich-batch-419.py, enrich-batch-42.py, enrich-batch-420.py, enrich-batch-421.py, enrich-batch-422.py, enrich-batch-423.py, enrich-batch-424.py, enrich-batch-425.py, enrich-batch-426.py, enrich-batch-427.py, enrich-batch-428.py, enrich-batch-429.py, enrich-batch-43.py, enrich-batch-430.py, enrich-batch-431.py, enrich-batch-432.py, enrich-batch-433.py, enrich-batch-434.py, enrich-batch-435.py, enrich-batch-436.py, enrich-batch-437.py, enrich-batch-438.py, enrich-batch-439.py, enrich-batch-44.py, enrich-batch-440.py, enrich-batch-441.py, enrich-batch-442.py, enrich-batch-443.py, enrich-batch-444.py, enrich-batch-445.py, enrich-batch-446.py, enrich-batch-447.py, enrich-batch-448.py, enrich-batch-449.py, enrich-batch-45.py, enrich-batch-450.py, enrich-batch-451.py, enrich-batch-452.py, enrich-batch-453.py, enrich-batch-454.py, enrich-batch-455.py, enrich-batch-456.py, enrich-batch-457.py, enrich-batch-458.py, enrich-batch-459.py, enrich-batch-46.py, enrich-batch-460.py, enrich-batch-461.py, enrich-batch-462.py, enrich-batch-463.py, enrich-batch-464.py, enrich-batch-465.py, enrich-batch-466.py, enrich-batch-467.py, enrich-batch-468.py, enrich-batch-469.py, enrich-batch-47.py, enrich-batch-470.py, enrich-batch-471.py, enrich-batch-472.py, enrich-batch-473.py, enrich-batch-474.py, enrich-batch-475.py, enrich-batch-476.py, enrich-batch-477.py, enrich-batch-478.py, enrich-batch-479.py, enrich-batch-48.py, enrich-batch-480.py, enrich-batch-481.py, enrich-batch-482.py, enrich-batch-483.py, enrich-batch-484.py, enrich-batch-485.py, enrich-batch-486.py, enrich-batch-487.py, enrich-batch-488.py, enrich-batch-489.py, enrich-batch-49.py, enrich-batch-490.py, enrich-batch-491.py, enrich-batch-492.py, enrich-batch-493.py, enrich-batch-494.py, enrich-batch-495.py, enrich-batch-496.py, enrich-batch-497.py, enrich-batch-498.py, enrich-batch-499.py, enrich-batch-5.py, enrich-batch-50.py, enrich-batch-500.py, enrich-batch-501.py, enrich-batch-502.py, enrich-batch-503.py, enrich-batch-504.py, enrich-batch-505.py, enrich-batch-506.py, enrich-batch-507.py, enrich-batch-508.py, enrich-batch-509.py, enrich-batch-51.py, enrich-batch-510.py, enrich-batch-511.py, enrich-batch-512.py, enrich-batch-513.py, enrich-batch-514.py, enrich-batch-515.py, enrich-batch-516.py, enrich-batch-517.py, enrich-batch-518.py, enrich-batch-519.py, enrich-batch-52.py, enrich-batch-520.py, enrich-batch-521.py, enrich-batch-522.py, enrich-batch-523.py, enrich-batch-524.py, enrich-batch-525.py, enrich-batch-526.py, enrich-batch-527.py, enrich-batch-528.py, enrich-batch-529.py, enrich-batch-53.py, enrich-batch-530.py, enrich-batch-531.py, enrich-batch-532.py, enrich-batch-533.py, enrich-batch-534.py, enrich-batch-535.py, enrich-batch-536.py, enrich-batch-537.py, enrich-batch-538.py, enrich-batch-539.py, enrich-batch-54.py, enrich-batch-540.py, enrich-batch-541.py, enrich-batch-542.py, enrich-batch-543.py, enrich-batch-544.py, enrich-batch-545.py, enrich-batch-546.py, enrich-batch-547.py, enrich-batch-548.py, enrich-batch-549.py, enrich-batch-55.py, enrich-batch-550.py, enrich-batch-551.py, enrich-batch-552.py, enrich-batch-553.py, enrich-batch-554.py, enrich-batch-555.py, enrich-batch-556.py, enrich-batch-557.py, enrich-batch-558.py, enrich-batch-559.py, enrich-batch-56.py, enrich-batch-560.py, enrich-batch-561.py, enrich-batch-562.py, enrich-batch-563.py, enrich-batch-564.py, enrich-batch-565.py, enrich-batch-566.py, enrich-batch-567.py, enrich-batch-568.py, enrich-batch-569.py, enrich-batch-57.py, enrich-batch-570.py, enrich-batch-571.py, enrich-batch-572.py, enrich-batch-573.py, enrich-batch-574.py, enrich-batch-575.py, enrich-batch-576.py, enrich-batch-577.py, enrich-batch-578.py, enrich-batch-579.py, enrich-batch-58.py, enrich-batch-580.py, enrich-batch-581.py, enrich-batch-582.py, enrich-batch-583.py, enrich-batch-584.py, enrich-batch-585.py, enrich-batch-586.py, enrich-batch-587.py, enrich-batch-588.py, enrich-batch-589.py, enrich-batch-59.py, enrich-batch-590.py, enrich-batch-591.py, enrich-batch-592.py, enrich-batch-593.py, enrich-batch-594.py, enrich-batch-595.py, enrich-batch-596.py, enrich-batch-597.py, enrich-batch-598.py, enrich-batch-599.py, enrich-batch-6.py, enrich-batch-60.py, enrich-batch-600.py, enrich-batch-601.py, enrich-batch-602.py, enrich-batch-603.py, enrich-batch-604.py, enrich-batch-605.py, enrich-batch-606.py, enrich-batch-607.py, enrich-batch-608.py, enrich-batch-609.py, enrich-batch-61.py, enrich-batch-610.py, enrich-batch-611.py, enrich-batch-612.py, enrich-batch-613.py, enrich-batch-614.py, enrich-batch-615.py, enrich-batch-616.py, enrich-batch-617.py, enrich-batch-618.py, enrich-batch-619.py, enrich-batch-62.py, enrich-batch-620.py, enrich-batch-621.py, enrich-batch-622.py, enrich-batch-623.py, enrich-batch-624.py, enrich-batch-625.py, enrich-batch-626.py, enrich-batch-627.py, enrich-batch-628.py, enrich-batch-629.py, enrich-batch-63.py, enrich-batch-630.py, enrich-batch-631.py, enrich-batch-632.py, enrich-batch-633.py, enrich-batch-634.py, enrich-batch-635.py, enrich-batch-636.py, enrich-batch-637.py, enrich-batch-638.py, enrich-batch-639.py, enrich-batch-64.py, enrich-batch-640.py, enrich-batch-641.py, enrich-batch-642.py, enrich-batch-643.py, enrich-batch-644.py, enrich-batch-645.py, enrich-batch-646.py, enrich-batch-647.py, enrich-batch-648.py, enrich-batch-649.py, enrich-batch-65.py, enrich-batch-650.py, enrich-batch-651.py, enrich-batch-652.py, enrich-batch-653.py, enrich-batch-654.py, enrich-batch-655.py, enrich-batch-656.py, enrich-batch-657.py, enrich-batch-658.py, enrich-batch-659.py, enrich-batch-66.py, enrich-batch-660.py, enrich-batch-661.py, enrich-batch-662.py, enrich-batch-663.py, enrich-batch-664.py, enrich-batch-665.py, enrich-batch-666.py, enrich-batch-667.py, enrich-batch-668.py, enrich-batch-669.py, enrich-batch-67.py, enrich-batch-670.py, enrich-batch-671.py, enrich-batch-672.py, enrich-batch-673.py, enrich-batch-674.py, enrich-batch-675.py, enrich-batch-676.py, enrich-batch-677.py, enrich-batch-678.py, enrich-batch-679.py, enrich-batch-68.py, enrich-batch-680.py, enrich-batch-681.py, enrich-batch-682.py, enrich-batch-683.py, enrich-batch-684.py, enrich-batch-685.py, enrich-batch-686.py, enrich-batch-687.py, enrich-batch-688.py, enrich-batch-689.py, enrich-batch-69.py, enrich-batch-690.py, enrich-batch-691.py, enrich-batch-692.py, enrich-batch-693.py, enrich-batch-694.py, enrich-batch-695.py, enrich-batch-696.py, enrich-batch-697.py, enrich-batch-698.py, enrich-batch-699.py, enrich-batch-7.py, enrich-batch-70.py, enrich-batch-700.py, enrich-batch-701.py, enrich-batch-702.py, enrich-batch-703.py, enrich-batch-704.py, enrich-batch-705.py, enrich-batch-706.py, enrich-batch-707.py, enrich-batch-708.py, enrich-batch-709.py, enrich-batch-71.py, enrich-batch-710.py, enrich-batch-711.py, enrich-batch-712.py, enrich-batch-713.py, enrich-batch-714.py, enrich-batch-715.py, enrich-batch-716.py, enrich-batch-717.py, enrich-batch-718.py, enrich-batch-719.py, enrich-batch-72.py, enrich-batch-720.py, enrich-batch-721.py, enrich-batch-722.py, enrich-batch-723.py, enrich-batch-724.py, enrich-batch-725.py, enrich-batch-726.py, enrich-batch-727.py, enrich-batch-728.py, enrich-batch-729.py, enrich-batch-73.py, enrich-batch-730.py, enrich-batch-731.py, enrich-batch-732.py, enrich-batch-733.py, enrich-batch-734.py, enrich-batch-735.py, enrich-batch-736.py, enrich-batch-737.py, enrich-batch-738.py, enrich-batch-739.py, enrich-batch-74.py, enrich-batch-740.py, enrich-batch-741.py, enrich-batch-742.py, enrich-batch-743.py, enrich-batch-744.py, enrich-batch-745.py, enrich-batch-746.py, enrich-batch-747.py, enrich-batch-748.py, enrich-batch-749.py, enrich-batch-75.py, enrich-batch-750.py, enrich-batch-751.py, enrich-batch-752.py, enrich-batch-753.py, enrich-batch-754.py, enrich-batch-755.py, enrich-batch-756.py, enrich-batch-757.py, enrich-batch-758.py, enrich-batch-759.py, enrich-batch-76.py, enrich-batch-760.py, enrich-batch-761.py, enrich-batch-762.py, enrich-batch-763.py, enrich-batch-764.py, enrich-batch-765.py, enrich-batch-766.py, enrich-batch-767.py, enrich-batch-768.py, enrich-batch-769.py, enrich-batch-77.py, enrich-batch-770.py, enrich-batch-771.py, enrich-batch-772.py, enrich-batch-773.py, enrich-batch-774.py, enrich-batch-775.py, enrich-batch-776.py, enrich-batch-777.py, enrich-batch-778.py, enrich-batch-779.py, enrich-batch-78.py, enrich-batch-780.py, enrich-batch-781.py, enrich-batch-782.py, enrich-batch-783.py, enrich-batch-784.py, enrich-batch-785.py, enrich-batch-786.py, enrich-batch-787.py, enrich-batch-788.py, enrich-batch-789.py, enrich-batch-79.py, enrich-batch-790.py, enrich-batch-791.py, enrich-batch-792.py, enrich-batch-793.py, enrich-batch-794.py, enrich-batch-795.py, enrich-batch-796.py, enrich-batch-797.py, enrich-batch-798.py, enrich-batch-799.py, enrich-batch-8.py, enrich-batch-80.py, enrich-batch-800.py, enrich-batch-801.py, enrich-batch-802.py, enrich-batch-803.py, enrich-batch-804.py, enrich-batch-805.py, enrich-batch-806.py, enrich-batch-807.py, enrich-batch-808.py, enrich-batch-809.py, enrich-batch-81.py, enrich-batch-810.py, enrich-batch-811.py, enrich-batch-812.py, enrich-batch-813.py, enrich-batch-814.py, enrich-batch-815.py, enrich-batch-816.py, enrich-batch-817.py, enrich-batch-818.py, enrich-batch-819.py, enrich-batch-82.py, enrich-batch-820.py, enrich-batch-821.py, enrich-batch-822.py, enrich-batch-823.py, enrich-batch-824.py, enrich-batch-825.py, enrich-batch-826.py, enrich-batch-827.py, enrich-batch-828.py, enrich-batch-829.py, enrich-batch-83.py, enrich-batch-830.py, enrich-batch-831.py, enrich-batch-832.py, enrich-batch-833.py, enrich-batch-834.py, enrich-batch-835.py, enrich-batch-836.py, enrich-batch-837.py, enrich-batch-838.py, enrich-batch-839.py, enrich-batch-84.py, enrich-batch-840.py, enrich-batch-841.py, enrich-batch-842.py, enrich-batch-843.py, enrich-batch-844.py, enrich-batch-845.py, enrich-batch-846.py, enrich-batch-847.py, enrich-batch-848.py, enrich-batch-849.py, enrich-batch-85.py, enrich-batch-850.py, enrich-batch-851.py, enrich-batch-852.py, enrich-batch-853.py, enrich-batch-854.py, enrich-batch-855.py, enrich-batch-856.py, enrich-batch-857.py, enrich-batch-858.py, enrich-batch-859.py, enrich-batch-86.py, enrich-batch-860.py, enrich-batch-861.py, enrich-batch-862.py, enrich-batch-863.py, enrich-batch-864.py, enrich-batch-865.py, enrich-batch-866.py, enrich-batch-867-fix.py, enrich-batch-867.py, enrich-batch-868.py, enrich-batch-869.py, enrich-batch-87.py, enrich-batch-871.py, enrich-batch-872.py, enrich-batch-873.py, enrich-batch-874.py, enrich-batch-875.py, enrich-batch-876.py, enrich-batch-877.py, enrich-batch-878.py, enrich-batch-879.py, enrich-batch-88.py, enrich-batch-880.py, enrich-batch-881.py, enrich-batch-882.py, enrich-batch-883.py, enrich-batch-884.py, enrich-batch-885.py, enrich-batch-886.py, enrich-batch-887.py, enrich-batch-888.py, enrich-batch-889.py, enrich-batch-89.py, enrich-batch-890.py, enrich-batch-891.py, enrich-batch-892.py, enrich-batch-893.py, enrich-batch-894.py, enrich-batch-895.py, enrich-batch-896.py, enrich-batch-897.py, enrich-batch-898.py, enrich-batch-899.py, enrich-batch-9.py, enrich-batch-90.py, enrich-batch-91.py, enrich-batch-92.py, enrich-batch-93.py, enrich-batch-94.py, enrich-batch-95.py, enrich-batch-96.py, enrich-batch-97.py, enrich-batch-98.py, enrich-batch-99.py, enrich-church-affiliation-from-org.py, enrich-fl-leadership.py, enrich-fl.py, enrich-judicial-1.py, enrich-judicial-2.py, enrich-melbourne.py, enrich-scorecard-v4.py, enrich-va-sheriffs-2026-09-04.py

**add (52):** add-aipac-footnotes.py, add-al-tn-new-members-2026-12-03.py, add-brevard-cities.py, add-brevard-const-officers.py, add-competitive-house-2026-batch5.py, add-competitive-house-2026-batch6.py, add-competitive-house-2026-batch7.py, add-competitive-house-2026-pass4-batch1.py, add-competitive-house-2026-pass4-batch2.py, add-competitive-house-2026-pass4-batch3.py, add-competitive-house-2026-pass4-batch4.py, add-desantis-claims.py, add-federal-refresh-2026-04.py, add-fishback.py, add-fl-batch.py, add-fl-governor-2026.py, add-fl-new-members-batch1-2026-12-03.py, add-fl-new-members-batch2-2026-12-03.py, add-fl-retiring-house-successors-2026.py, add-governors-2026-batch1.py, add-governors-2026-batch2.py, add-governors-2026-batch3.py, add-governors-2026-batch4-final.py, add-in-new-members-2026-12-03.py, add-ky-senate-2026-full-slate.py, add-ky-senate-2026-primary.py, add-kyle-evans-gay.py, add-major-city-mayors-2026.py, add-me-senate-2026-jackson-stub.py, add-melbourne-fl.py, add-missing-federal-figures.py, add-nv-hi-new-members-2026-12-03.py, add-open-house-seats-2026-batch1.py, add-open-house-seats-2026-batch2.py, add-open-house-seats-2026-batch3.py, add-open-house-seats-2026-batch4.py, add-open-senate-seats-2026.py, add-puerto-rico.py, add-senate-challengers-2026-batch1.py, add-senate-challengers-2026-batch2.py, add-soros-prosecutors.py, add-state-ags-sos-2026-batch1.py, add-state-ags-sos-2026-batch2.py, add-state-execs-2026-roundout.py, add-state-leg-leadership-2026.py, add-tier-labels-v5.6.py, add-tx-glenrose-missing-2026-08-17.py, add-tx-local-roster-2026-08-16.py, add-va-county-boards-2026-12-05.py, add-va-nov-2026-ballot-stubs.py, add-va-sheriffs-roster-2026-09-04.py, add-wv-new-members-2026-12-03.py

**apply (31):** apply-2026-primary-upsets.py, apply-born-alive-vote.py, apply-congress-handover-batch2-2026-12-03.py, apply-congress-handover-batch3-pilot5-2026-12-03.py, apply-congress-handover-batch3-rest-2026-12-03.py, apply-congress-handover-conflated-pilot1-2026-12-03.py, apply-congress-handover-conflated-rest5-2026-12-03.py, apply-congress-handover-house-replacement-seats-2026-12-03.py, apply-congress-handover-il-senate-stratton-2026-12-03.py, apply-congress-handover-ok-senate-early-2026-12-03.py, apply-congress-handover-pilot10-2026-12-03.py, apply-congress-handover-specials-2026-12-03.py, apply-congress-handover-tx-senate-talarico-2026-12-03.py, apply-iran-senate-vote-may2026.py, apply-iran-war-powers-vote.py, apply-laken-riley-vote.py, apply-ndaa-2026-vote.py, apply-protect-children-vote.py, apply-results-al-2026.py, apply-results-final-cleanup-2026-12-01.py, apply-results-ga-2026.py, apply-results-governors-batch1-2026-12-01.py, apply-results-ky-senate-2026.py, apply-results-us-house-nov2026-general-batch1.py, apply-results-us-house-nov2026-general-batch2.py, apply-results-us-senate-nov2026-general.py, apply-results-va-primary-2026-08-04.py, apply-save-act-vote.py, apply-tiered-question-variants.py, apply-va-city-council-2026-09-05.py, apply-women-sports-vote.py

**fix (15):** fix-angela-paxton.py, fix-dual-record-clobbers.py, fix-fernandez-nf1.py, fix-four-office-tier.py, fix-fxbg-footnotes-2026-12-11.py, fix-fxbg-websites-2026-12-05.py, fix-ghost-status-lost-candidates-2026-12-01.py, fix-governor-dups-batch4.py, fix-governor-incumbent-dups.py, fix-nonpersonal-campaign-websites.py, fix-spotsylvania-bos-2026-12-05.py, fix-spotsylvania-sb-2026-12-05.py, fix-stafford-2026-12-05.py, fix-stafford-photos-2026-12-05.py, fix-va-bos-terms-2026-12-05.py

**scripts/ (10):** scripts/apply-oh-senate-early-handover-2026-12-15.py, scripts/fix-ca-redistrict-district-field-2026-12-04.py, scripts/fix-ca-redistrict-round2-2026-12-04.py, scripts/fix-general-verify-2026-12-04.py, scripts/fix-stale-active-2026-12-04.py, scripts/fxbg-add-carter-2026-12-04.py, scripts/fxbg-portraits-apply-2026-12-04.py, scripts/fxbg-sitting-officials-enrich-2026-12-04.py, scripts/patch-src-0823-affirm.py, scripts/verify-src-0823-affirm.py

**flag (7):** flag-senate-class2-incumbents-2026.py, flag-sitting-house-incumbents-2026-cleanup.py, flag-sitting-house-incumbents-2026.py, flag-state-delegates-2026.py, flag-state-executives-2026.py, flag-state-legislators-2026.py, flag-va-delegates-fl-gov-2026.py

**dedup (4):** dedup-andre-dickens.py, dedup-batch-suffix-records.py, dedup-garrity-2026-06.py, dedup-merge-records.py

**rescore (4):** rescore-federal-expanded.py, rescore-house-by-party.py, rescore-state-leg-by-party.py, rescore-top-50-federal.py

**backfill (2):** backfill-status-field.py, backfill-v5-new-categories.py

**correct (2):** correct-ia-mislabeled-senate-2026-12-01.py, correct-me-mislabeled-2026-12-01.py

**disambiguate (2):** disambiguate-mike-thompson.py, disambiguate-rick-west.py

**migrate (2):** migrate-rubric-to-v2.py, migrate-v5-rubric-structure.py

**resolve (2):** resolve-conflicting-office-dups.py, resolve-remaining-dups.py

**score (2):** score-fxbg-rowe-crump.py, score-platform-gaps.py

**update (2):** update-fredericksburg-council.py, update-tx18-menefee.py

**bank (1):** bank-tx-local-websites-2026-08-16.py

**finalize (1):** finalize-house-coverage-2026.py

**mark (1):** mark-retiring-house-2026.py

**populate (1):** populate-scores.py

