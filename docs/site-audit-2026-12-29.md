# usmcmin.com Full-Site Audit (458 pages) — 2026-12-29

Server: `python3 -m http.server 8132` in `~/.openclaw/worktrees/com-1229` (session kind-summit:5c82674162d0).
Driver: `scripts/ci/full-site-audit.mjs` (playwright, 4080x3024 mobile viewport, both themes).

## Blue-link sweep: CLEAN except two
- certificate.html — FIXED (was #0b1627 on white; now slate #334155 + underline; verified both themes)
- scorecard.html — FIXED (was #0071e3 on white; now slate #334155; verified both themes)
- REMAINING:
  - ai-mission-voyage.html: `div.workon-actions > a#wkUPrimary.workon-btn` rgb(21,35,63) both themes
  - certificate.html: `p.hint > a` rgb(27,42,71) both themes (the other link on the page — only the .primary-btn was fixed)

## Fixed/sticky bars after scroll (mobile)
- div#welcomeModal fixed top-0: 4 pages — scorecard.html, resolute/index.html, resolute.html, citizen.html.
  The welcome modal is a modal overlay; "fixed" may be by design. Check whether it should appear at all on scroll / whether it blocks content.
- nav fixed top-0: 3 pages — portfolio.html, finance/investing.html, ai-portfolio.html. These are the odd navs that did NOT get the .public-top-nav treatment (only the 6 .public-top-nav pages do). They hide on scroll? No — they stay. Fix: give them the same hide-on-scroll behavior or the shared nav.
- nav.public-top-nav sticky top-0: 3 — direct-booking.html, bow-arrow/booking.html, bow-arrow/index.html. Sticky = stays visible. These SHOULD hide on scroll-down per the new behavior. They have .public-top-nav but stay — because the hide-on-scroll JS may not run on them, or their CSS overrides. INVESTIGATE: the 6 nav pages (bow-arrow.html, ai.html, etc.) hide correctly; these 3 don't.
- div.filters sticky: 2 — family-captain-heartbeat.html, family-captain-sovereign.html (filter bars — sticky may be intentional for filtering UX; confirm with Adam)
- div#progressBanner.progress-banner sticky: 1 — family-captain-voyage.html (progress banner — likely intentional)
- div.lease-nav sticky: 1 — mid-term-rental.html (lease nav — likely intentional)

## Light mode
- 10 pages default dark on phones: ai-portfolio, ai-mission-voyage, bible-translations, certificate, finance/*, scorecard, resolute*, citizen, portfolio. Fixed: certificate, scorecard, resolute/index, resolute, citizen (now default light).
- REMAINING dark-default: ai-portfolio.html, ai-mission-voyage.html, bible-translations.html, finance/investing.html, finance/retirement.html, portfolio.html. These are the "dark by design" pages from the original audit — Adam may want them light-default too. CONFIRM.

## Other checks (clean)
- No sideways overflow on any of 458 pages.
- No console errors.
- Main content bars at page top: only the 3 fixed-nav pages (see above).

## Next steps
1. Fix the 2 remaining blue links (ai-mission-voyage wkUPrimary; certificate p.hint a).
2. Make the 3 public-top-nav pages (direct-booking, bow-arrow/booking, bow-arrow/index) hide nav on scroll like the other 6.
3. Decide: portfolio/finance/ai-portfolio navs — give them .public-top-nav too, or leave?
4. Confirm with Adam: welcomeModal behavior, sticky filter/progress/lease bars (likely keep), dark-default pages.
