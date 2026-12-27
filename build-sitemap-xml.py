#!/usr/bin/env python3
"""Generate sitemap.xml index and sitemap shards from the HTML inventory.

Categorizes pages so search engines see the right priorities:
  1.0  homepage
  0.9  primary commerce hubs (mission, coaching, books, shop, about)
  0.8  sub-brand index/landing pages
  0.7  sub-brand detail pages, RESOLUTE Citizen scorecard hubs
  0.6  fitness cert pages, council notes
  0.5  individual candidate profiles (bulk)
  0.4  individual issue pages
Operations dashboards (auth-gated) are excluded — they live in robots.txt Disallow.
"""
from __future__ import annotations  # `str | None` hints crash /usr/bin/python3 (3.9) otherwise

import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent
BASE_URL = "https://usmcmin.com"
TODAY = date.today().isoformat()
MAX_URLS_PER_SHARD = 5000

# Auth-gated / private pages — exclude from sitemap, also disallowed in robots.txt.
# Criteria: page shows personal finances, booking ops data, or the login page itself.
# bow-arrow/booking.html and bow-arrow/guests.html are PUBLIC (direct-book + guest info).
EXCLUDE = {
    # Finance dashboards (personal / family financial data)
    "finance/finance.html",
    "finance/financial-command.html",
    "finance/financial-onboarding.html",
    "finance/stewardship-dashboard.html",
    # sprint-1014: the rest of the edge-gated (401) finance pages. Keep in step
    # with FINANCE_PUBLIC in ~/usmcmin-com-worker/worker.js -- anything under
    # finance/ that is not public there is gated and must never be listed here.
    "finance/debt.html",
    "finance/forecast.html",
    "finance/review.html",
    # Crypto dashboard (shows positions)
    "c5isr/dashboard.html",
    # Bow & Arrow ops (internal; shows revenue, expenses, guest data)
    "bow-arrow/dashboard.html",
    "bow-arrow/calendar.html",
    "bow-arrow/cleaning.html",
    "bow-arrow/comms.html",
    "bow-arrow/financials.html",
    "bow-arrow/maintenance.html",
    # Login page itself — no SEO value
    "bow-arrow/login.html",
    # Cohort feed preview — gives away upcoming Telegram posts; keep unindexed
    "ai-boot-camp-heartbeat.html",
}

# Priority overrides for high-value pages
HIGH_PRIORITY = {
    "index.html": (1.0, "weekly"),
    "mission.html": (0.9, "monthly"),
    "coaching.html": (0.9, "monthly"),
    "consulting.html": (0.9, "monthly"),
    "books.html": (0.9, "monthly"),
    "shop.html": (0.9, "monthly"),
    "about.html": (0.9, "monthly"),
    "pricing.html": (0.8, "monthly"),
    "direct-booking.html": (0.8, "monthly"),
    "father.html": (0.8, "monthly"),
    "husband.html": (0.8, "monthly"),
        # AI Boot Camp — main URL is /ai-boot-camp.html.
    # Bump priority to 0.8 when actively recruiting.
    "ai-boot-camp.html": (0.6, "monthly"),
    "ai-boot-camp-tools.html": (0.5, "monthly"),
    # ai-boot-camp-heartbeat.html intentionally excluded from sitemap —
    # noindex,nofollow on the page itself; URL stays alive for direct links.
    "citizen.html": (0.9, "weekly"),
    "citizen-table.html": (0.8, "weekly"),
    "citizen-issues.html": (0.7, "weekly"),
    "citizen-rankings.html": (0.9, "daily"),     # live A-F leaderboard — primary CTA
    "national-map.html": (0.8, "weekly"),        # state-average choropleth (build-national-map.py)
    "find-my-reps.html": (0.9, "weekly"),
    "scoring-system.html": (0.85, "monthly"),    # rubric explainer
    "methodology-foreign-influence.html": (0.75, "monthly"),
    "petition.html": (0.8, "monthly"),
    "compare.html": (0.7, "weekly"),
    "races/index.html": (0.85, "weekly"),
    "council-notes.html": (0.6, "weekly"),
    "sitemap.html": (0.5, "monthly"),
    "bow-arrow/index.html": (0.7, "monthly"),
    "c5isr/index.html": (0.8, "weekly"),
    "c5isr/stewardship-manual.html": (0.7, "monthly"),
    "wire.html": (0.85, "weekly"),
    "local.html": (0.85, "weekly"),
    "tmc-husband/index.html": (0.85, "weekly"),
    "fleet/index.html": (0.6, "weekly"),
    "finance/index.html": (0.8, "monthly"),
    "finance/financial-intake.html": (0.8, "monthly"),
    "finance/consulting.html": (0.7, "monthly"),
    "fitness/index.html": (0.85, "monthly"),
    "fitness/fitness-intake.html": (0.8, "monthly"),
    "fitness/trainer.html": (0.7, "monthly"),
    "melaleuca/index.html": (0.7, "monthly"),
}

def priority_for(rel: str) -> tuple[float, str]:
    if rel in HIGH_PRIORITY:
        return HIGH_PRIORITY[rel]
    if rel.startswith("fitness/cert-"):
        return (0.6, "monthly")
    if rel.startswith("candidates/"):
        return (0.5, "monthly")
    if rel.startswith("races/"):
        return (0.8, "weekly")
    if rel.startswith("issues/"):
        return (0.4, "monthly")
    return (0.5, "monthly")

def collect():
    urls = []
    for path in sorted(ROOT.rglob("*.html")):
        rel = path.relative_to(ROOT).as_posix()
        if rel.startswith(".") or rel in EXCLUDE:
            continue
        # Test fixtures for the business review gate: never published (2026-12-27).
        if rel.startswith("fxbg/commerce/scripts/fixtures-full-review-gate/"):
            continue
        # Skip the redirect-only stubs — sitemap should point to canonical URLs
        if rel in {"scorecard.html", "scorecard-table.html", "fitness/fitness.html", "resolute.html", "resolute/index.html"}:
            continue
        # A page that tells crawlers noindex, or that only redirects, is not a
        # sitemap URL. 113 were listed on 2026-10-04 (folded business stubs,
        # fleet/*, finance/debt|forecast|review, private/*, 404.html).
        # Scan the whole <head>, not a fixed prefix. Course pages carry 15-60 KB
        # of inline CSS ahead of their robots meta, so the old 8,000-character
        # window listed ai-boot-camp-tools.html and ai-boot-camp-sovereign.html
        # (both noindex) in the sitemap (2026-11-16).
        text = path.read_text(encoding="utf-8", errors="ignore")
        head_end = _HEAD_END_RE.search(text)
        head = text[: head_end.start()] if head_end else text[:8000]
        if _NOINDEX_RE.search(head) or _REFRESH_RE.search(head):
            continue
        # A page whose canonical names another URL is a duplicate, not a
        # sitemap URL (legacy-max portfolio copies, c5isr/finance legacy pages;
        # 2026-10-06).
        if _canonical_elsewhere(rel, head):
            continue
        prio, freq = priority_for(rel)
        urls.append((rel, prio, freq))
    return urls

_HEAD_END_RE = re.compile(r"</head\s*>", re.I)
_NOINDEX_RE = re.compile(r"""<meta[^>]+name=["']robots["'][^>]+content=["'][^"']*noindex""", re.I)
_REFRESH_RE = re.compile(r"""<meta[^>]+http-equiv=["']refresh""", re.I)
_CANON_RE = re.compile(r"""<link[^>]+rel=["']canonical["'][^>]*href=(?:"([^"]+)"|'([^']+)')""", re.I)

def _canonical_elsewhere(rel: str, head: str) -> bool:
    m = _CANON_RE.search(head)
    if not m:
        return False
    def norm(url: str) -> str:
        url = url.split("#")[0].split("?")[0].replace("://www.", "://").rstrip("/")
        for tail in ("/index.html", ".html"):
            if url.endswith(tail):
                url = url[: -len(tail)]
        return url
    return norm(m.group(1) or m.group(2)) != norm(loc_for(rel))

def loc_for(rel: str) -> str:
    return f"{BASE_URL}/{rel}" if rel != "index.html" else f"{BASE_URL}/"

def shard_name(kind: str, suffix: str | None = None) -> str:
    if suffix:
        return f"sitemap-{kind}-{suffix}.xml"
    return f"sitemap-{kind}.xml"

def shard_key(rel: str) -> str:
    if rel.startswith("candidates/"):
        parts = rel.split("/")
        state = parts[1] if len(parts) > 2 else "misc"
        return f"candidates-{state}"
    if rel.startswith("races/"):
        return "races"
    if rel.startswith("issues/"):
        return "issues"
    return "navigation"

def shard_urls(urls):
    grouped = {}
    for item in urls:
        grouped.setdefault(shard_key(item[0]), []).append(item)

    shards = []
    for key in sorted(grouped):
        items = grouped[key]
        if len(items) <= MAX_URLS_PER_SHARD:
            shards.append((shard_name(key), items))
            continue
        for index in range(0, len(items), MAX_URLS_PER_SHARD):
            chunk = items[index:index + MAX_URLS_PER_SHARD]
            shards.append((shard_name(key, f"{index // MAX_URLS_PER_SHARD + 1:03d}"), chunk))
    return shards

def render_urlset(urls):
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for rel, prio, freq in urls:
        lines += [
            "  <url>",
            f"    <loc>{loc_for(rel)}</loc>",
            f"    <lastmod>{TODAY}</lastmod>",
            f"    <changefreq>{freq}</changefreq>",
            f"    <priority>{prio:.2f}</priority>",
            "  </url>",
        ]
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"

def render_index(shards):
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for filename, _urls in shards:
        lines += [
            "  <sitemap>",
            f"    <loc>{BASE_URL}/{filename}</loc>",
            f"    <lastmod>{TODAY}</lastmod>",
            "  </sitemap>",
        ]
    lines.append("</sitemapindex>")
    return "\n".join(lines) + "\n"

_LASTMOD_RE = re.compile(r"<lastmod>[^<]*</lastmod>")

def write_if_changed(path: Path, content: str) -> int:
    """Write only when something other than the <lastmod> dates differs."""
    if path.exists():
        existing = path.read_text()
        if _LASTMOD_RE.sub("", existing) == _LASTMOD_RE.sub("", content):
            return 0
    path.write_text(content)
    return 1

if __name__ == "__main__":
    urls = collect()
    shards = shard_urls(urls)

    # Remove old generated shard files so renamed/deleted states do not linger.
    keep = {filename for filename, _shard in shards}
    for old in ROOT.glob("sitemap-*.xml"):
        if old.name not in keep:
            old.unlink()

    # A date-only rewrite is not a change. Rewriting every <lastmod> daily left
    # ~56 uncommitted files in the worktree, which trips the non-fleet-dirty
    # guard in fleet-dashboard-refresh.sh and froze the live Fleet Command
    # Center twice (2026-09-22..28, 2026-09-30..10-03).
    written = 0
    for filename, shard in shards:
        written += write_if_changed(ROOT / filename, render_urlset(shard))

    # The index carries one <lastmod> per shard. When any shard really changed,
    # rewrite the index too so crawlers see a fresh date; otherwise its dates
    # would stay frozen at whatever day the shard *set* last changed.
    out = ROOT / "sitemap.xml"
    if written:
        out.write_text(render_index(shards))
        written += 1
    else:
        written += write_if_changed(out, render_index(shards))
    print(f"Wrote {out} with {len(urls)} URLs across {len(shards)} shards "
          f"({written} file(s) changed)")
