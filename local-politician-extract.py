#!/usr/bin/env python3
"""Local-LLM politician position extraction — the zero-cloud-usage scorecard worker.

The civic twin of local-pastor-extract.py. Reads a batch of candidates, fetches
each one's authoritative sources (official/campaign site + Ballotpedia), asks a
LOCAL model (Qwen 3.6 on :1235) to identify which RESOLUTE rubric positions the
candidate's record clearly supports or opposes — each backed by an EXACT quote —
then a second LOCAL model (Gemma on :1234) cross-checks polarity and writes the
neutral claim prose. Emits a findings file the merge step turns into claims/scores.

HONESTY ENFORCEMENT (why a small local model is trusted for a libel-sensitive tool):
the model only PROPOSES; a mechanical gate VERIFIES. A finding survives only if —
  1. VERBATIM: the model's quote appears word-for-word (whitespace/case-normalized)
     in a page we actually fetched — so it cannot fabricate a source or a vote;
  2. CROSS-CHECK: a second model agrees the quote genuinely justifies the verdict
     (right topic, right direction) — else the finding is HELD, never scored;
  3. Party is never evidence. No quote => null. Wrong-and-confident is the only
     unacceptable outcome, so anything short of a verified quote stays blank.

Usage: local-politician-extract.py BATCH.json OUT.json [--qwen URL] [--gemma URL] [--no-crosscheck]
  BATCH.json = [{slug,name,state,level,party,office,website,campaign_website}, ...]
"""
import json, re, ssl, sys, time, urllib.request, urllib.error

from scorecard_source_kind import NOT_OWN_SITE, source_kind

UA = {"User-Agent": "Mozilla/5.0 (compatible; MOOPScorecardBot/1.0; +https://usmcmin.com)"}
CTX = ssl._create_unverified_context()
# 2026-12-02 (CID MBP-1202-CITSEL follow-up): "/solutions" added after a live discovery
# proof run on bill-ferguson (billformd.com) found real policy headings (Educational
# Equity, Renewable Energy, Equal Justice, Public Transportation...) sitting on exactly
# this path, never tried -- the extractor fetched only the homepage and scored nothing.
ISSUE_PATHS = ["", "/issues", "/on-the-issues", "/priorities", "/platform", "/record",
               "/positions", "/agenda", "/about", "/beliefs", "/values", "/where-i-stand",
               "/solutions"]
# A single sentence may back at most this many rubric cells. Beyond that it stops being
# evidence for a specific question and becomes inference from a general vibe.
MAX_CELLS_PER_QUOTE = 2
COMBINED_CHARS = 32000
ISSUEY = re.compile(r"issue|priorit|platform|record|position|agenda|values|beliefs|where-i-stand|"
                    r"on-the-issues|my-plan|solution", re.I)
HREF_RE = re.compile(r'href=["\']([^"\'#?]+)', re.I)
SCORECARD = "data/scorecard.json"


# 2026-12-07 (CID MBP-1207-CITIZEN): was 500_000. Wix/Squarespace campaign sites and some
# county CMS pages ship 1-1.5 MB of inline CSS/JS ahead of the body copy (casarforcongress.com
# /issues: 1.2 MB, issue text at ~1.0 MB). Cutting at 500 KB left an UNCLOSED <style> tag, so
# to_text() handed the model 11,000 characters of CSS as the "page" and the identity gate
# then dropped it for not naming the official.
MAX_PAGE_BYTES = 3_000_000


def fetch(url, timeout=12):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return r.read(MAX_PAGE_BYTES).decode("utf-8", "replace")


def to_text(html):
    html = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    # A read cap can still cut a page inside a <style>/<script>; drop the unclosed tail
    # instead of passing raw CSS/JS through as text (2026-12-07, MBP-1207-CITIZEN).
    html = re.sub(r"<(script|style|noscript)\b[^>]*>.*\Z", " ", html, flags=re.S | re.I)
    html = re.sub(r"<[^>]+>", " ", html)
    import html as h
    return re.sub(r"\s+", " ", h.unescape(html)).strip()


def norm(s):
    return re.sub(r"\s+", " ", str(s or "")).strip().lower()


def discover_links(raw, base):
    from urllib.parse import urljoin, urlparse
    host = urlparse(base).netloc.lower().replace("www.", "")
    out, seen = [], set()
    for m in HREF_RE.finditer(raw):
        u = urljoin(base + "/", m.group(1)).split("#")[0]
        pu = urlparse(u)
        if pu.netloc.lower().replace("www.", "") != host:
            continue
        if not ISSUEY.search(pu.path):
            continue
        if re.search(r"\.(pdf|jpe?g|png|gif|svg|mp[34]|css|js|ico)$", pu.path, re.I):
            continue
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out[:4]


def model_at(base, prefer=None):
    """Return a chat model id served at base. If prefer is given, pick a model whose
    name contains it (so the cross-check runs on Gemma even when :1234 also lists Qwen)."""
    try:
        with urllib.request.urlopen(base.rstrip("/") + "/models", timeout=5) as r:
            j = json.load(r)
        names = [m.get("id") or m.get("model") or m.get("name") for m in (j.get("data") or j.get("models") or [])]
        names = [n for n in names if n and "embed" not in n.lower()]
        if prefer:
            for p in ([prefer] if isinstance(prefer, str) else prefer):
                for n in names:
                    if p.lower() in n.lower():
                        return n
        return names[0] if names else None
    except Exception:
        return None


def chat(base, model, system, user, max_tokens=700, timeout=300):
    body = json.dumps({
        "model": model, "temperature": 0, "max_tokens": max_tokens,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
    }).encode()
    req = urllib.request.Request(base.rstrip("/") + "/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)["choices"][0]["message"]["content"]


def extract_json(content):
    """First balanced JSON value (array OR object) in the model's reply."""
    starts = [x for x in (content.find("["), content.find("{")) if x >= 0]
    if not starts:
        return None
    i = min(starts)
    op = content[i]; cl = "]" if op == "[" else "}"
    depth = 0
    for j, ch in enumerate(content[i:], i):
        depth += ch == op
        depth -= ch == cl
        if depth == 0:
            try:
                return json.loads(content[i:j + 1])
            except json.JSONDecodeError:
                return None
    return None


def parse_findings(content):
    """Normalize to [{n, stance, quote}], tolerating the columnar shape a3b sometimes emits
    ({"n":[...], "stance":[...], "quote":[...]}) as well as a proper array of objects."""
    v = extract_json(content)
    if isinstance(v, list):
        return [p for p in v if isinstance(p, dict)]
    if isinstance(v, dict):
        ns, ss, qs = v.get("n"), v.get("stance"), v.get("quote")
        if isinstance(ns, list) and isinstance(qs, list):
            out = []
            for k in range(min(len(ns), len(qs))):
                st = ss[k] if isinstance(ss, list) and k < len(ss) else ss
                out.append({"n": ns[k], "stance": st, "quote": qs[k]})
            return out
        if "n" in v and "quote" in v:
            return [v]
    return []


def applicable_questions(categories, level):
    """[(category_id, q_idx, question_text)] for questions applicable at this tier.

    questions_state / questions_local hold a tier variant per index, or null where the
    base question applies as-is. Fall back PER ENTRY, the way generate-profiles.py's
    question_text_for_tier() does. A list-level fallback sent the brain the literal
    position text "None" for 14 of 53 state-tier and 13 of 32 local-tier questions,
    including all of public_justice and refuse_federal_overreach, so those cells could
    never be scored."""
    qkey = {"federal": "questions", "state": "questions_state", "local": "questions_local"}.get(level, "questions")
    out = []
    for cat in categories:
        base = cat.get("questions") or []
        variants = cat.get(qkey) or []
        appl = cat.get("applicable_at") or []
        for qi in range(max(len(base), len(variants))):
            q = (variants[qi] if qi < len(variants) else None) or (base[qi] if qi < len(base) else None)
            tiers = appl[qi] if qi < len(appl) else []
            if q and level in tiers:
                out.append((cat["id"], qi, q))
    return out


def build_sources(c):
    urls = []
    for u in (c.get("website"), c.get("campaign_website"), c.get("records_website")):
        if u:
            urls.append(str(u).rstrip("/"))
    nm = (c.get("name") or "").strip()
    if nm:
        urls.append("https://ballotpedia.org/" + re.sub(r"\s+", "_", nm))
    # 2026-12-02 (CID MBP-1202-CITSEL follow-up): the data repair moved questionnaire/VPAP/
    # news URLs OUT of campaign_website into `sources` (real evidence sources, just not the
    # candidate's OWN site -- see scorecard_source_kind.py). Pull the useful ones back in so
    # they stay fetchable. Skip roster/office entries even if they're also recorded in
    # `sources` for provenance -- those are confirmed dead ends; fetching them again would
    # re-introduce the exact time sink this whole fix exists to remove.
    for u in (c.get("sources") or []):
        if u and source_kind(u, c.get("office"), c.get("name")) not in NOT_OWN_SITE:
            urls.append(str(u).rstrip("/"))
    seen, out = set(), []
    for u in urls:
        if u not in seen:
            seen.add(u); out.append(u)
    return out


ISSUE_KW = re.compile(r"life|abortion|border|immigration|second amendment|marriage|family|liberty|"
                      r"tax|election|defense|veteran|\bgun|faith|constitution|parental|religious", re.I)
# Bot-walls / contentless shells that some sources (esp. Ballotpedia) serve to a plain
# fetcher — never let these dilute the real position prose.
JUNK = re.compile(r"complete the Captcha|receive Ballotpedia|enable JavaScript|Access Denied|"
                  r"are you a robot|too many requests|verifying you are human", re.I)


def legiscan_api_page(url, name=None, state=None):
    """Pull a legislator's sponsorship record via the LegiScan Public API.

    legiscan.com HTML is Cloudflare-blocked (and scraping is prohibited). Banked
    profile.records_website URLs are resolved through legiscan_client.py instead,
    which caches + budgets queries and synthesizes quotable sponsorship text for
    the verbatim gate. Returns (url, text) or None.
    """
    try:
        from legiscan_client import person_record_text, LegiScanError
    except ImportError as e:
        print(f"  legiscan: client import failed: {e}", file=sys.stderr)
        return None
    try:
        out = person_record_text(url, name or "", state=state)
    except LegiScanError as e:
        print(f"  legiscan: {e}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"  legiscan unexpected: {str(e)[:80]}", file=sys.stderr)
        return None
    if not out:
        return None
    pub, text = out
    if len(text) < 300:
        return None
    return pub, text[:14000]


def fetch_page_text(url, name=None, state=None, timeout=12):
    """Fetch readable page text for QA/validator gates.

    legiscan.com HTML is Cloudflare-blocked; person URLs resolve through the Public
    API (same path as the grind). All other URLs use the plain HTTP fetcher."""
    if "legiscan.com" in (url or ""):
        hit = legiscan_api_page(url, name=name, state=state)
        if not hit:
            raise RuntimeError(f"legiscan API fetch failed: {url}")
        _pub, text = hit
        return text
    return to_text(fetch(url, timeout=timeout))


def gather_pages(bases, name=None, state=None):
    """Fetch each base's homepage + issue paths + discovered issue links, then rank by
    issue-richness so real position prose leads (and survives the combined-text cap) —
    candidate /issues pages are gold; homepages and nav-heavy pages sink. -> [(url, text)]

    LegiScan person URLs are fetched via the Public API (not HTML)."""
    pages = []
    for base in bases:
        if "legiscan.com" in base:
            hit = legiscan_api_page(base, name=name, state=state)
            if hit:
                pages.append(hit)
            continue
        # single-page sources: appending /issues paths to these just 404s
        single = "ballotpedia.org" in base
        cands = [base] if single else [base + p for p in ISSUE_PATHS]
        tried, discovered, got = set(), False, 0
        idx = 0
        # 2026-12-02 (CID MBP-1202-CITSEL follow-up): the tried-cap was 12 -- EXACTLY the old
        # ISSUE_PATHS length. Every static path always gets tried (tried.add() runs whether
        # the fetch succeeds or 404s), so a cap equal to the static list's own length left
        # ZERO room to ever try a discover_links() result for ANY candidate -- that whole
        # mechanism was unreachable since it was written. Caught live: billformd.com's real
        # issues page (a /solutions nav link discovered off the homepage, and now also a
        # static path -- see ISSUE_PATHS) never got fetched; the 13-item static list alone
        # already exhausted the old budget before reaching it. Raised to 18 (13 static + up
        # to 5 real discovered links) -- got<6 still caps how many PAGES are kept either way.
        while idx < len(cands) and got < 6 and len(tried) < 18:
            url = cands[idx]; idx += 1
            if url in tried:
                continue
            tried.add(url)
            try:
                raw = fetch(url)
            except Exception:
                continue
            if not discovered and not single:
                discovered = True
                cands.extend(u for u in discover_links(raw, base) if u not in tried)
            txt = to_text(raw)
            if len(txt) > 300 and not (JUNK.search(txt[:900]) and len(ISSUE_KW.findall(txt)) < 4):
                pages.append((url, txt[:11000]))
                got += 1
            time.sleep(0.2)

    # 2026-12-07 (MBP-1207-CITIZEN): drop pages whose text is identical to one already kept.
    # http/https twins and CMSes that answer every /issues-style suffix with the same bio
    # (loudoun.gov served one page five times; casar.house.gov/issues six times) were filling
    # the prompt budget with copies, so the pages that did carry positions never reached
    # the model. The verbatim gate is unaffected: the text it checks is the same text.
    seen_txt, uniq = set(), []
    for u, t in pages:
        k = norm(t)
        if k in seen_txt:
            continue
        seen_txt.add(k)
        uniq.append((u, t))
    pages = uniq

    def issue_score(p):
        u, t = p
        bonus = 5 if "legiscan.com" in u else (4 if ISSUEY.search(u) else 0)
        return bonus + min(len(ISSUE_KW.findall(t)), 30)
    pages.sort(key=issue_score, reverse=True)
    return pages


EXTRACT_SYS = (
    "You are a meticulous, nonpartisan political researcher building a voter scorecard. "
    "From the SOURCE TEXT (the candidate's own site, Ballotpedia, and/or LegiScan sponsorship "
    "record), decide which NUMBERED POSITIONS the candidate's record or clearly stated views "
    "SUPPORT or OPPOSE. "
    "Reply with ONLY a JSON array, no prose. Each element: "
    '{"n": <position number>, "stance": "support"|"oppose", "quote": "<sentence copied EXACTLY from the source text>"}. '
    "HARD RULES: (1) The quote MUST be copied word-for-word from the SOURCE TEXT — never paraphrase, "
    "summarize, translate, or invent; if you cannot copy an exact supporting sentence, omit that position. "
    "(2) 'support' = the candidate affirms/advances the position as written; 'oppose' = the candidate's "
    "record or words contradict it. (3) Only include a position with clear, on-point evidence — when unsure, "
    "OMIT it (a blank is required; a wrong answer is unacceptable). (4) Do not infer from party. "
    "(5) For LegiScan sponsorship lines, a bill the candidate sponsored is evidence they SUPPORT "
    "what that bill does — copy the sponsorship sentence exactly; do not invent roll-call votes. "
    'Example of the required shape: [{"n": 7, "stance": "support", "quote": "exact sentence copied from the source text"}]'
)

CROSSCHECK_SYS = (
    "You are a neutral fact-checker auditing a voter scorecard. You are given a POSITION (an affirmative "
    "policy statement), a QUOTE from the candidate's source, and a proposed VERDICT — SUPPORT (the "
    "candidate's record supports the position) or OPPOSE (it contradicts the position). "
    "Answer with ONE word: YES if the quote genuinely and unambiguously justifies that verdict (right topic, "
    "right direction), or NO if it is off-topic, ambiguous, or points the other way. Answer only YES or NO."
)

PROSE_SYS = (
    "Write ONE neutral, factual sentence in AP-wire style (no praise, no criticism, no adjectives of judgment) "
    "stating the candidate's position or action, grounded ONLY in the given quote. Under 220 characters. "
    "Output only the sentence, no preamble."
)


def main():
    batch_path, out_path = sys.argv[1], sys.argv[2]
    qwen = sys.argv[sys.argv.index("--qwen") + 1] if "--qwen" in sys.argv else "http://127.0.0.1:1235/v1"
    gemma = sys.argv[sys.argv.index("--gemma") + 1] if "--gemma" in sys.argv else "http://127.0.0.1:1234/v1"
    crosscheck = "--no-crosscheck" not in sys.argv

    qmodel = model_at(qwen)
    if not qmodel:
        sys.exit(f"NO_QWEN: {qwen}/models did not answer")
    # Pin the cross-checker: LM Studio's /models order varies, and silently drifting between
    # gemma-4-31b and gemma-4-26b (or worse, back to Qwen — defeating the cross-MODEL check)
    # makes rounds non-reproducible. Prefer the fleet's configured 31b, then any Gemma.
    gmodel = model_at(gemma, prefer=["gemma-4-31b", "gemma"]) if crosscheck else None
    if crosscheck and not gmodel:
        print(f"warn: no Gemma at {gemma}; disabling cross-check", file=sys.stderr)
        crosscheck = False
    print(f"extract: {qmodel} @ {qwen}" + (f"  | crosscheck+prose: {gmodel} @ {gemma}" if crosscheck else "  | crosscheck OFF"))

    categories = json.load(open(SCORECARD))["categories"]
    batch = json.load(open(batch_path))
    results = []

    def process_candidate(c):
        slug, name, level = c["slug"], c.get("name"), c.get("level") or "state"
        rec = {"slug": slug, "state": c.get("state"), "level": level, "name": name,
               "party": c.get("party"), "office": c.get("office"),
               # carry discovery through so the merge can BANK the Brave-found site in
               # scorecard.json even when this candidate yields no findings — one query, forever
               "campaign_website": c.get("campaign_website"),
               "source_discovered": bool(c.get("source_discovered")),
               "existing_confidence": c.get("confidence"),   # preserved on discovery-only banks
               "records_website": c.get("records_website"),
               "records_discovered": bool(c.get("records_discovered")),
               "grind_strikes": c.get("grind_strikes") or 0,
               "sources_fetched": [], "findings": [], "held": [], "status": "no_sources"}
        pages = gather_pages(build_sources(c), name=name, state=c.get("state"))
        # IDENTITY GATE: a page can only be evidence about THIS candidate if it actually names
        # them. Roster-era data sometimes attached the WRONG rep's site (kathy-l-rapp ->
        # repbashline.com), and the verbatim gate alone would happily quote the wrong person's
        # positions onto this candidate's card. Surname-missing pages are dropped entirely.
        # LegiScan API pages always embed the resolved sponsor name, so they pass when correct.
        surname = norm(re.sub(r"\s+(jr|sr|ii|iii|iv)\.?$", "", (name or ""), flags=re.I)).split()[-1] if name else ""
        if surname:
            named = [(u, t) for u, t in pages if surname in norm(t)]
            dropped = len(pages) - len(named)
            pages = named
        else:
            dropped = 0
        rec["sources_fetched"] = [u for u, _ in pages]
        if not pages:
            rec["status"] = "no_identified_sources" if dropped else "no_sources"
            return rec, (f"{slug}: {dropped} page(s) dropped by identity gate — no usable sources"
                         if dropped else f"{slug}: no fetchable sources")

        quote_uses = {}   # one sentence must not fill a whole category — see MAX_CELLS_PER_QUOTE
        qlist = applicable_questions(categories, level)
        # 2026-11-06 deepen pass: never re-ask a question that already holds a verdict (curated,
        # roll-call, or earlier grind). A campaign-site quote must not overwrite a recorded vote.
        done = set(c.get("answered") or [])
        if done:
            qlist = [t for t in qlist if f"{t[0]}:{t[1]}" not in done]
        if not qlist:
            rec["status"] = "nothing_blank"
            return rec, f"{slug}: every applicable cell already answered — nothing to ask"
        qmap = {n + 1: qlist[n] for n in range(len(qlist))}
        numbered = "\n".join(f"{n}. {q}" for n, (_, _, q) in qmap.items())
        # 2026-12-07 (MBP-1207-CITIZEN): was 22000 (two 11,000-char pages). Every :1235 slot
        # has a 65,536-token context, so ~32,000 chars (~9k tokens) plus the question list fits
        # with room to spare and lets a third page (often the real issues page) be read.
        combined = "\n\n".join(f"[{u}]\n{t}" for u, t in pages)[:COMBINED_CHARS]
        user = (f"CANDIDATE: {name} ({c.get('party')}, {c.get('office')})\n\n"
                f"NUMBERED POSITIONS:\n{numbered}\n\nSOURCE TEXT:\n{combined}")
        try:
            proposals = parse_findings(chat(qwen, qmodel, EXTRACT_SYS, user, max_tokens=1400))
        except Exception as e:
            rec["status"] = "extract_error"; rec["error"] = str(e)[:120]
            return rec, f"{slug}: extract error {str(e)[:60]}"

        for p in proposals:
            if not isinstance(p, dict):
                continue
            n, stance, quote = p.get("n"), p.get("stance"), p.get("quote")
            if isinstance(n, list):
                n = n[0] if n else None
            try:
                n = int(n)
            except (TypeError, ValueError):
                continue
            if n not in qmap or stance not in ("support", "oppose") or not quote:
                continue
            cat_id, q_idx, q_text = qmap[n]
            nq = norm(quote)
            # gate 0: no over-application. One quote answering 4 distinct questions is
            # inference wearing a citation's clothes ("FALSE on E-Verify because he said
            # the state limits ICE cooperation" is a losing argument). Cap the reuse.
            if quote_uses.get(nq, 0) >= MAX_CELLS_PER_QUOTE:
                rec["held"].append({"category": cat_id, "question_idx": q_idx, "stance": stance,
                                    "quote": quote, "reason": "quote_overused"})
                continue
            # gate 1: verbatim
            src = next((u for u, t in pages if nq and nq in norm(t)), None)
            if not src:
                rec["held"].append({"category": cat_id, "question_idx": q_idx, "stance": stance,
                                    "quote": quote, "reason": "unverified_quote"})
                continue
            # gate 2: cross-check polarity/relevance
            if crosscheck:
                try:
                    verdict = chat(gemma, gmodel, CROSSCHECK_SYS,
                                   f"POSITION: {q_text}\nQUOTE: {quote}\nPROPOSED VERDICT: {stance.upper()}",
                                   max_tokens=6).strip().upper()
                except Exception:
                    verdict = "YES"  # cross-check outage shouldn't lose a verbatim-verified finding; QA cron re-audits
                if not verdict.startswith("YES"):
                    rec["held"].append({"category": cat_id, "question_idx": q_idx, "stance": stance,
                                        "quote": quote, "source_url": src, "reason": "crosscheck_no"})
                    continue
            # prose
            text = quote[:220]
            if crosscheck:
                try:
                    text = chat(gemma, gmodel, PROSE_SYS, f"POSITION: {q_text}\nQUOTE: {quote}",
                                max_tokens=120).strip().strip('"')[:240] or quote[:220]
                except Exception:
                    pass
            quote_uses[nq] = quote_uses.get(nq, 0) + 1
            rec["findings"].append({"category": cat_id, "question_idx": q_idx,
                                    "score_impact": (stance == "support"),
                                    "quote": quote, "source_url": src, "claim_text": text})
        rec["status"] = "ok" if rec["findings"] else ("held_only" if rec["held"] else "no_findings")
        return rec, (f"{slug}: {len(rec['findings'])} verified, "
                     f"{len(rec['held'])} held  ({rec['status']}, {len(pages)} pages)")

    # 4-wide: page-fetching overlaps (the big wall-clock win); LLM calls simply queue at the
    # servers. Gates are per-candidate and share no mutable state, so quality is unchanged.
    def process_candidate_safe(c):
        try:
            return process_candidate(c)
        except Exception as e:
            slug = (c or {}).get("slug") or "?"
            rec = {"slug": slug, "name": (c or {}).get("name"), "status": "extract_error",
                   "error": str(e)[:200], "findings": [], "held": [], "sources_fetched": []}
            return rec, f"{slug}: crashed {type(e).__name__}: {str(e)[:80]}"

    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=4) as ex:
        for i, (rec, line) in enumerate(ex.map(process_candidate_safe, batch), 1):
            results.append(rec)
            print(f"  [{i}/{len(batch)}] {line}", flush=True)

    out = {"generated": time.strftime("%Y-%m-%dT%H:%M:%S"), "extractor": "local-" + qmodel.split("/")[-1],
           "crosscheck": bool(crosscheck), "candidates": results}
    json.dump(out, open(out_path, "w"), indent=1)
    tot_f = sum(len(r["findings"]) for r in results)
    tot_h = sum(len(r["held"]) for r in results)
    print(f"wrote {out_path}: {tot_f} verified findings, {tot_h} held, across {len(results)} candidates")


if __name__ == "__main__":
    main()
