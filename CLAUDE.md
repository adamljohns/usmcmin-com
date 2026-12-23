# usmcmin.com — Working Notes for Claude

**Deploy rules are canonical in `DEPLOY-DOCTRINE.md` at the repo root — read it before any deploy-affecting change. It covers both sites and outranks any conflicting note or lane rule.**

**Private steward pages (finance dashboards, Bow & Arrow ops pages, C5iSR dashboard, personal-outreach) are NOT in this repo since 2026-10-14.** They are R2-only and edge-gated by the Worker; edit them in `~/usmcmin-com-private/` and publish with `~/Scripts/usmcmin-com-private-publish.sh`. Never recreate those paths here (DEPLOY-DOCTRINE.md rule 3b).

> **What this is:** the Uniting, Serving, Mentoring, and Counseling Ministries static website (`git@github.com:adamljohns/usmcmin-com`),
> served from **Cloudflare R2 via the `usmcmin-com` Worker** and **auto-deploying from `main`** (`git push` = deploy; a GitHub Action syncs to R2 in ~2-4 min — GitHub Pages is DISABLED entirely; rollback procedure lives in `~/usmcmin-com-worker/ROLLBACK.md`). Two subsystems:
> 1. **RESOLUTE Citizen** voter scorecard (~8,500 officials). Source of truth is `data/scorecard/`
>    (one file per state, ~97 MB in all — use `scorecard_store.py`, never `Read` it into context;
>    `data/scorecard.json` is a built file that git ignores). `data/states/*`, `data/index.json`,
>    and `candidates/**` are **derived — do not hand-edit**. Built by the in-repo Python scripts.
> 2. **Course pages** (`family-captain*.html`, `ai-mission*.html`, `ai-boot-camp*.html`, per-week pages) — first
>    built by the separate `usmcmin-build` repo, but **now maintained in this repo**: that builder is not
>    on this Mac and the pages have been hand-edited here since (several commits in November 2026).
>    Treat the HTML here as the source and edit it in place; regenerating from `usmcmin-build` would undo
>    those fixes. The brand/voice/tier rules below still govern them.
>
> **Read `AGENTS.md` first** for the scorecard side (full 316-script catalog, build pipeline, source-vs-derived
> data map). `MAINTENANCE.md` is the scorecard update playbook — note its hard rules: web-verify every election
> result before publishing, and **commit AND push together** (a background sync runs `git reset --hard origin/main`).
>
> **Build / preview / deploy (scorecard):** after a data edit, run the pipeline from `AGENTS.md`
> (`python3 build-data.py` → `generate-profiles.py` → …; all Python stdlib). Preview with
> `python3 -m http.server 8888` then open `/citizen.html`. **Don't push to `main` directly — use a branch + PR.**

## Brand voice
- Captain voice: direct, calm, plain. Talk to one operator, not a crowd.
- NO hype. No "revolutionary/game-changing/unlock/supercharge."
  No exclamation-point enthusiasm. Honesty over salesmanship —
  the "Captain's Call" recs tell people what to SKIP, and that's the brand.

## Visual rules
- Palette: silver-grey + navy (dark theme is the default). Soft sage + light gray accents.
  The token is still named `--gold`, but it renders slate `#5B6370` in the light theme and silver
  `#A8B0BC` in dark — `color: var(--gold)` gives grey, not gold. Check `:root` in `assets/css/main.css`.
- TFC private track uses bronze #CE8E31 (text-bronze #8B5A1F, deeper button bronze #B07320)
  + slate #1E293B. USMC public track uses USMC navy + gold.
- No neon. No animations. No hover-jiggles. Static, calm, scannable.
- WCAG AA contrast minimum. Never encode meaning in hue alone — pair color with a
  letter, label, or shape.

## Tier system (S/A/B/C)
- S = START HERE (10–15%). A = CORE (30–40%). B = DEPTH (30–40%). C = OPTIONAL (15–20%).
- If everything is S, nothing is. Hold the distribution line.
- Visual: bronze S, slate A, sage B, gray C. Letter in white on a 32px circle, top-left
  of every task/tool card. Card border (2px) matches tier. C-tier cards at 80% opacity.
- Filter chip "Show S+A only" on Compass + Sovereign filter rows.

## Two-track architecture
(Describes the original `usmcmin-build` generator. The course pages are now edited in this repo — see the note at the top.)
- TRACK=usmc → 5-week public (Watchman lexicon, AI Mission branding).
- TRACK=fc   → 7-week private (Captain lexicon, TFC visual identity, Armada order:
  Vision → Body → Spiritual → Husbanding → Fathering → Finance → Sabbath).
- One `build/site_pages.py` source. `fc_track_builder.py` + `watchman_track_builder.py`
  are post-processors. Per-week pages emit only on TRACK=fc.

## Out of scope unless asked
- Don't touch the Heartbeat Posts page.
- Don't rewrite task/tool content (it's been through 6 iterations).
- Don't build wizards/quizzes.

## Before any page is "done"
- Open it in a browser. Verify at ~390px width.
- Type-checking ≠ feature-checking — actually look at it.

## Visual verification — Playwright is available

Playwright is installed on this Mac but is **not** on PATH, **not** global npm,
and **not** the Python package — `which playwright` and `import playwright`
both fail while it is perfectly usable. The definitive signal is the browser
cache at `~/Library/Caches/ms-playwright/`.

Drive it by absolute path (Node resolves modules from the *script's* directory,
so a script written to /tmp fails with MODULE_NOT_FOUND even with the right cwd):

```js
const { chromium } = require('/Users/moop_bot_pro/Scripts/cdp-tmc/node_modules/playwright-core');
const b = await chromium.launch({ headless: true });
```

Serve the repo locally (`python3 -m http.server 8931`) rather than using
`file://` — these pages read `localStorage`, and seeding it needs
`context.addInitScript()` so it lands before page scripts run.

**Render anything visual before calling it done.** On 2026-08-05 the course HUD
passed a DOM-stub test on every value and was still broken on screen: it sat
underneath the `position:fixed` nav, and a geometrically-correct 25% progress
bar was invisible because its gradient started at a 12%-alpha colour. A stub
verifies logic; only a browser verifies layout and contrast.
