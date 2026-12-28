# AGENTS.md — Agent guide for the usmcmin-com repo

**Deploy rules are canonical in `DEPLOY-DOCTRINE.md` at the repo root — read it before any deploy-affecting change. It covers both sites and outranks any conflicting note or lane rule.**

**Private steward pages (finance dashboards, Bow & Arrow ops pages, C5iSR dashboard, personal-outreach) are NOT in this repo since 2026-10-14.** They are R2-only and edge-gated by the Worker; edit them in `~/usmcmin-com-private/` and publish with `~/Scripts/usmcmin-com-private-publish.sh`. Never recreate those paths here (DEPLOY-DOCTRINE.md rule 3b).

> **For any AI agent or human contributor walking into this repo for the
> first time. Read this BEFORE running any script.**

## TL;DR

This is the **Uniting, Serving, Mentoring, and Counseling Ministries** website. The flagship feature is
**RESOLUTE Citizen** — a Christian voter scorecard for ~8,500 elected
officials across all 50 states + DC + PR.

- **Live**: https://usmcmin.com — served from **Cloudflare R2** (bucket `usmcmin-com-site`) via the `usmcmin-com` Worker since 2026-07-03; a GitHub Action (`.github/workflows/deploy-r2.yml`) syncs the repo root → R2 on every push to `main` (~2-4 min). **`git push` = deploy, unchanged for all agents.** GitHub Pages is DISABLED entirely (its build exceeded the 1 GB limit and was erroring); rollback procedure lives in `~/usmcmin-com-worker/ROLLBACK.md`. Do NOT hand-upload to R2.
- **Static site** — no backend, no database
- **Source of truth**: the scorecard master in `data/scorecard/` (one file per state plus `_head.json`),
  loaded and saved only through `scorecard_store.py`. Everything else is derived. `data/scorecard.json` is a
  **built** file since December 2026: git ignores it and the deploy job joins it for the site.
- **Deploy**: `git push origin main` is the deploy (see DEPLOY-DOCTRINE.md and MAINTENANCE.md). Work from a fresh origin/main in a clean worktree; never from a shared dirty checkout.
- **Remote**: SSH (`git@github.com:adamljohns/usmcmin-com.git`).

## The dev loop

After editing the scorecard master (via any of the scripts below), ALWAYS run these two commands in order:

```bash
python3 build-data.py          # regenerates per-state files + index.json
python3 generate-profiles.py   # regenerates 8,500+ candidate profile HTMLs
```

`build-data.py` is idempotent and includes sanity checks. Most enrichment
and add-* scripts call it at the end of their `main()` automatically.

To preview locally:
```bash
python3 -m http.server 8888    # then open http://localhost:8888/citizen.html
```

### Reading and writing the master

```python
import scorecard_store
sc = scorecard_store.load()      # {'meta', 'categories', 'candidates'}, same shape as always
scorecard_store.save(sc)         # writes only the state files that changed
```

An older script that still opens `data/scorecard.json` itself needs no edit to run once:
`python3 scorecard_store.py run old-script.py --its-flags` joins the file, runs the script and folds the
result back in. `python3 scorecard_store.py check` says whether the master is sound.

## Repo conventions Adam expects

- **Small, sharp commits.** Detailed multi-paragraph messages.
- **Cite sources verbatim.** Every commit names its data source URL.
- **Note what was deliberately not included.** So future readers know
  what was deferred vs. forgotten.
- **No fabricated data.** If you can't verify a name/score from a
  primary source, don't add it. Adam would rather have gaps than fakes.
- **Push to `main` only per DEPLOY-DOCTRINE.md**: build, run the tests
  and `bin/profile-bio-check.py`, then push. Score changes to named figures are supervised (MAINTENANCE.md section 6).
- **Don't skip `build-data.py`** after editing the master. Per-state
  files will go stale and the site will serve mismatched data.

---

## Core script catalog (by purpose)

The repo also contains many numbered, one-off enrichment batch scripts. The
table below lists the reusable entry points; use `rg --files -g '*.py'` when
you need to locate a historical batch.

### 🏗️ Build / regen (run after data edits)

| Script | Purpose |
|--------|---------|
| `build-data.py` | **Splitter.** master → public per-state JSONs + index.json. Atomic writes, sanity checks, idempotent. Supports `--dry` and `--quiet`. Run this after ANY scorecard edit. |
| `scorecard_store.py` | **Load and save the master.** Also `check`, `join`, `split`, `run`, `sha`, `discard` on the command line. |
| `generate-profiles.py` | Writes all 8,500+ candidate profile HTMLs. ~12 sec full rebuild. |
| `generate-issues.py` | Generates per-issue HTMLs from `data/issues.json`. |
| `build-sitemap-xml.py` | Regenerates `sitemap.xml` from the actual file inventory. Run when adding/removing pages. |
| `build-places.py` | Regenerates `data/places.json` (Find My Reps autocomplete). |
| `build-zips.py` | Fetches the Census ZCTA-to-CD CSV and rebuilds `data/zips.json`. |
| `build-stats.py` | Builds `data/stats.json` (coverage stats for the site stats panel). |

### 📥 Add candidates (when expanding the roster)

| Script | Purpose |
|--------|---------|
| `add-state-batch.py` | Bulk-add state legislators from a research JSON file. Most-used pattern. |
| `add-fl-batch.py` | Florida-specific batch (Supreme Court, Tallahassee, St. Pete, Ft Lauderdale, Hialeah). |
| `add-melbourne-fl.py` | Melbourne / Brevard County local officials. |
| `add-brevard-cities.py` | Brevard County cities. |
| `add-brevard-const-officers.py` | Brevard constitutional officers (Sheriff, Clerk, Tax Collector, Property Appraiser, Supervisor of Elections). |
| `add-puerto-rico.py` | Puerto Rico delegate + officials. |
| `add-fishback.py` | James Fishback (FL Gov 2026). |
| `add-fl-governor-2026.py` | FL gubernatorial 2026 candidates. |
| `add-aipac-footnotes.py` | AIPAC-related claim sourcing for federal officials. |
| `add-soros-prosecutors.py` | Soros-funded prosecutor tracking. |
| `add-desantis-claims.py` | DeSantis claim catalog. |
| `add-federal-refresh-2026-04.py` | Federal-roster refresh after the April 2026 reshuffles. |

### 🧬 Enrich existing candidates

| Script | Purpose |
|--------|---------|
| `enrich-profiles.py` | Generic enrichment from a research JSON. |
| `enrich-fl.py` | FL state-specific: Twitter, voting record notes, sources. |
| `enrich-fl-leadership.py` | FL Senate President + House Speaker tags. |
| `enrich-melbourne.py` | Brevard-area state reps. |
| `enrich-elections.py` | `next_election_date`, `seat_up_next` per per-state cycle rules. Idempotent. |
| `enrich-phones.py` | Direct DC office phone + bioguide ID for every US Sen/House member. Source: `unitedstates.github.io/congress-legislators`. |
| `enrich-federal-social-local.py` | Facebook, YouTube, district-office addresses + phones for federal officials. Source: same congress-legislators project. |
| `enrich-state-leadership.py` | Speakers + Senate Presidents in 50 states. Wikipedia infobox parser. |
| `enrich-from-openstates.py` | Bulk enrichment from OpenStates API. |

### 🌐 Fetch (download external data)

| Script | Purpose |
|--------|---------|
| `fetch-photos.py` | Wikipedia / Wikimedia Commons portrait fetcher. Filter flags: `--state XX`, `--level X`, `--office X`, `--retry`, `--all`. Idempotent — skips candidates with photos already on disk. |
| `fetch-bioguide-photos.py` | Official Congressional headshots from `bioguide.congress.gov`. 99% federal coverage. Run AFTER `enrich-phones.py` so bioguide IDs are populated. |
| `fxbg-portraits-apply-2026-12-04.py` | One-off: official portraits for sitting Fredericksburg (city) officials, sourced from fredericksburgva.gov and fxbgschools.us. Converts pre-fetched sources (city site is Cloudflare-blocked to plain HTTP/non-signed-in browsers — use the `browser` tool with a signed-in profile) to the standard `assets/photos/{state}/{slug}.jpg` convention. Idempotent, `--dry` supported. Provenance: `assets/photos/va/FREDERICKSBURG-SOURCES.md`. |

**2026-12-04, Principal's decision:** official portraits published by a local government on its own website may be used for that government's sitting officials, with source and credit recorded; removed on request from the official or the government. (CID SRC-1204-FXBG-PORTRAITS — supersedes the stricter no-local-photos stance from the same-day SRC-1204-FXBG-PROFILES pass, which had stopped short pending exactly this authorization.)

### 🩹 Fix / one-off

| Script | Purpose |
|--------|---------|
| `fix-duplicates-and-typo.py` | Resolves duplicate slugs (state, slug) collisions + fixes the historical "historical historically" typo. Run if `build-data.py` reports duplicate slug warnings. |
| `fix-angela-paxton.py` | Angela Paxton-specific record fix. |
| `score-fxbg-rowe-crump.py` | Fredericksburg-specific scoring. |
| `update-fredericksburg-council.py` | Fredericksburg City Council updates. |

### 📊 Optimize / audit (performance + integrity)

| Script | Purpose |
|--------|---------|
| `optimize-photos.py` | Resample + recompress oversized photos. Handles both JPEG and PNG-saved-as-JPG. Default: photos >100 KB → 400 px max width, quality 75. **Run after every new photo fetch.** |
| `audit-photos.py` | Verifies every photo is a valid JPEG/PNG + every scorecard reference points to a real file. Auto-deletes bad downloads. |
| `build-webp.py` | Converts every assets/photos/{state}/{slug}.jpg to a sibling .webp via ImageMagick. Profile template emits `<picture>` with both — modern browsers (>96%) get the smaller WebP, older ones fall back to JPEG. Skips already-converted files. **Run after `optimize-photos.py`.** |
| `build-minify.py` | Minifies `assets/css/profile.css` → `profile.min.css`, `assets/css/main.css` → `main.min.css`, `assets/js/profile.js` → `profile.min.js`. CSS: ~20% reduction. JS: ~26% reduction. **Run after editing the source CSS or JS.** |

### 📝 Claims / scoring infrastructure

| Script | Purpose |
|--------|---------|
| `extract-claims.py` | Extracts atomic claims from `notes` blobs into structured `claims[]`. |
| `apply-claims.py` | Applies curated claims into scorecard. |
| `apply-aipac-adjustments.py` | AIPAC-related score adjustments. |
| `apply-soros-adjustments.py` | Soros prosecutor score adjustments. |
| `auto-approve-high-confidence.py` | Auto-approves claims above a confidence threshold. |
| `populate-scores.py` | Scoring populator (legacy generic). |
| `populate-footnotes.py` | Footnote population. |
| `seed-state-assemblies.py` | Bulk-seed legislative chambers in a state. |
| `curate-spanberger-demo.py` | Spanberger profile demonstration data. |
| `source_bias.py` | Helper for `data/source_bias.json` lookups. |

---

## Data files (what's source-of-truth, what's derived)

### Source of truth — edit these directly (or via scripts above)

| File | Description |
|------|-------------|
| `data/scorecard/` | **Master roster + scores.** One file per state, plus `_head.json` (meta, categories, record order). Always through `scorecard_store.py`, never by hand. |
| `data/elections.json` | Per-state elections-admin info (registration deadlines, voter-status URLs, admin phones). |
| `data/issues.json` | Issue-drilldown content. |
| `data/source_bias.json` | Domain → media-bias lookup (AllSides, Ad Fontes). |

### Built/derived — DO NOT EDIT BY HAND

| File | Built by | Notes |
|------|----------|-------|
| `data/scorecard.json` | `scorecard_store.py join` | The whole master in one file, for the site and for old scripts. Not in git. |
| `data/states/*.json` | `build-data.py` | Public per-state slices. Fast-loader for citizen.html and find-my-reps.html. |
| `data/lists/*.json` | `build-data.py` | Small copy of each state (~3%) that the list, table, compare, petition, map and profile pages download, through `assets/js/state-list.js`. Checked by `test-state-lists.py`; rebuild alone with `build-data.py --lists-only`. |
| `data/index.json` | `build-data.py` | State directory + meta + categories. |
| `data/places.json` | `build-places.py` | City/county/state autocomplete. |
| `data/zips.json` | `build-zips.py` | ZIP → state + US House CD. |
| `data/stats.json` | `build-stats.py` | Coverage stats. |

---

## Front-end shared assets

| Path | Owner | Notes |
|------|-------|-------|
| `assets/css/main.css` | hand-edited | Site-wide styles, all pages. |
| `assets/css/profile.css` | hand-edited | Profile page styles, extracted from generate-profiles.py. **Edit directly.** |
| `assets/js/main.js` | hand-edited | Site-wide JS. |
| `assets/js/profile.js` | hand-edited | Profile page JS, extracted from generate-profiles.py. **Edit directly.** |
| `assets/photos/{state}/{slug}.jpg` | `fetch-*` + `optimize-photos.py` | Candidate portraits. ~217 MB total, ~3,255 images. |
| `assets/icons/` | hand-managed | Site icons (PNG + SVG). |
| `assets/og/og-citizen.jpg` | hand-built (ImageMagick) | 1200×630 social-share card for the scorecard. |

**Important**: `profile.css` and `profile.js` were originally inlined in
the profile template (~30 KB CSS + ~8 KB JS × 8,500 profiles = ~330 MB
duplication). Extracted on 2026-04-29. Edit them directly going forward.
The profile template (`generate-profiles.py`) just emits a `<link>` and
`<script src>` to them.

**The minified `.min.css` and `.min.js` siblings are what visitors
actually load.** Run `python3 build-minify.py` after editing the source
CSS or JS. The HTML pages (and the profile template) all reference the
`.min` versions; the unminified versions stay in the repo for
diffability.

**Service worker**: `/sw.js` is registered from citizen.html,
citizen-table.html, citizen-issues.html, and find-my-reps.html. It
pre-caches the shell + critical CSS/JS/JSON on install, then runs
network-first for HTML and cache-first for static assets. Bump
`SW_VERSION` in `sw.js` when shipping a major shell change so existing
visitors pick up the new shell on their next nav.

**WebP photos**: Every `.jpg` in `assets/photos/` has a sibling
`.webp` (built by `build-webp.py`). The profile template emits
`<picture>` with both, so WebP-capable browsers get a 58% smaller
download and older browsers transparently fall back to JPEG. Run
`build-webp.py` after fetching new photos.

---

## Site URLs (for testing + sharing)

| URL | What |
|-----|------|
| `/` | Uniting, Serving, Mentoring, and Counseling Ministries home |
| `/citizen.html` | Main scorecard, card view |
| `/citizen-table.html` | Scorecard table view |
| `/citizen-issues.html` | Issue drilldown |
| `/find-my-reps.html` | Search by ZIP / city / county / state |
| `/candidates/{state}/{slug}.html` | Individual candidate profile |
| `/changelog.html` | Public changelog |
| `/sitemap.xml` | All 8,760 URLs |
| `/robots.txt` | Crawl rules |
| `/AGENTS.md` | This file |

---

## Recent major work (chronological)

- **2026-04** — Foundational scorecard, photos, navigation, contact buttons,
  Find My Reps, ZIP lookup, election countdowns, leadership tags
- **2026-04-29** — Optimization sweep #1: photos 958→217 MB, CSS extraction
  (200 MB), JS extraction (70 MB), icons 51→15 MB, SEO upgrade
  (og:image, JSON-LD Person, twitter:card on every profile)
- **2026-04-30** — Optimization sweep #2: minification, WebP, service worker

---

## Anti-patterns (don't do these)

- ❌ Don't edit `data/states/*.json` or `data/index.json` directly. They're regenerated.
- ❌ Don't fetch photos to assets/photos manually without running `optimize-photos.py`.
- ❌ Don't push to `main` without building and running the checks first (DEPLOY-DOCTRINE.md).
- ❌ Don't skip `--no-verify`, `--force`, or commit-amending without explicit user permission.
- ❌ Don't fabricate names/scores. Verify from a primary source or skip.
- ❌ Don't put per-candidate logic in `profile.js` or `profile.css`. Those files are static + cached.

---

## Questions agents commonly have

**Q: I want to add a new official. Which script?**
A: `add-state-batch.py` for state legislators. For one-off additions
(commissioners, mayors, sheriffs), write a small `add-<topic>.py` modeled
on the existing pattern in `add-melbourne-fl.py`.

**Q: I want to update phones / Twitter / district offices for federal officials.**
A: `enrich-phones.py` for direct DC phones (uses bioguide IDs).
`enrich-federal-social-local.py` for FB/YT/district offices. Both pull
from the unitedstates.github.io community dataset.

**Q: I added new photos. What now?**
A: Run `optimize-photos.py` to compress them. Then `python3 build-data.py`
and `python3 generate-profiles.py` so the new photo paths render.

**Q: How do I add a new state's legislative leadership?**
A: Run `enrich-state-leadership.py --all`. It queries Wikipedia for each
state's Speaker / Senate President articles and tags matched candidates.

**Q: I broke something. How do I revert?**
A: `git log --oneline -10` to find the last good commit, then
`git reset --hard <commit>`. Don't force-push without asking Adam.

---

*Last updated: 2026-07-13 after the Cloudflare R2 cutover and site-health pass.*

## People: profile rules
Creating or editing a person (birthdates, family lines, bio sources): read docs/profile-rules.md first. Check: `python3 bin/profile-bio-check.py` before push.
