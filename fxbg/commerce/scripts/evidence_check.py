"""Shared evidence check for commerce factor marks (Principal's A, 2026-12-07).

"Weak evidence is earning green marks ... a price is not proof of integrity. Tighten the evidence
check so price lines and similar do not count." Every path that turns a quote into a GREEN factor
mark calls this module: the local-model round (local-commerce-extract.py and merge-commerce-local.py)
and the full review (full-review-build-patch.py and apply-full-review-patch.py).

The rules come from the published rubric, fxbg/commerce/methodology.html:
  Green = "Affirmative evidence this factor passes." Absence of bad news is not Green.
  #1 Ownership clarity       "Who owns/operates it? Real address?"
  #3 Christ-centered brand   Type A "Explicitly Christian business — faith is public identity"
  #5 Worker dignity          "Public signal on how people are treated?"
  #6 Community fruit         "Local root or extractive?"
  #8 Financial integrity     "Scam-adjacent? Licensed/transparent?"
  #9 Digital integrity       "Can a neighbor actually reach them?"
For each of those factors the quote must itself BE one of the evidence types listed in EVIDENCE
below (a checkable fact that answers that factor's question). Anything else does not count:
  * weak — a price, fee, offer or discount; opening hours; a customer review; a product or topic
    list; a bare heading; a slogan or self-description with no checkable fact;
  * wrong factor — a real evidence type, but for a different factor's question.
Factors #2 Truth, #4 Family safety, #7 Reliability and #10 Network worthiness have no written
quote rule, so no quote can move them to Green on its own.

classify(factor, quote) -> {"verdict": "sound"|"weak"|"wrong_factor", "kind": str, "why": str}
counts(factor, quote)   -> True only for "sound".
"""
from __future__ import annotations

import re

NUM_WORDS = r"(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred)"

# ── evidence types per factor (what the factor's published question asks for) ─────────────────
EVIDENCE: dict[str, list[tuple[str, re.Pattern, str]]] = {
    "financial_integrity": [
        ("license-number", re.compile(r"\b(licen[cs]e|registration|reg\.|certificate|contractor|dpor|nmls)\b[^.]{0,25}?"
                                      r"(#|no\.?|number|:)?\s*[A-Z]{0,4}[-\s]?\d[\d\-]{3,}", re.I),
         "a license or registration number someone can look up"),
        ("named-regulator", re.compile(r"\b(fdic|ncua|sipc|finra|bbb|better business bureau)\b", re.I),
         "a named regulator, deposit insurer or BBB rating"),
        ("warranty-term", re.compile(r"\b(warrant(y|ies|ied)|guarantee[sd]?)\b|\bcovers?\b.{0,30}\b(parts|labor|labour|workmanship)\b", re.I),
         "a written warranty or guarantee, or one with a stated term"),
        ("bond-insurance-amount", re.compile(r"\b(bond(ed)?|insur\w*|liability)\b.{0,40}\$\s?\d|\$\s?\d[\d,.]*\s*(million|m)?\b.{0,40}\b(bond|insur\w*|liability)", re.I),
         "a stated bond or insurance amount"),
        ("nonprofit-status", re.compile(r"\b501\s?\(c\)\s?\(3\)|\bnon-?profit (organi[sz]ation|ministry|corporation|health system|learning center)"
                                        r"|\bincorporated\b.{0,60}\bnon-?profit", re.I),
         "a stated nonprofit filing status"),
        ("named-certification", re.compile(r"\bboard[- ]certifi\w*|\b[A-Z]{3,6} CERTIFIED\b|\bcertified by (the )?[A-Z]"),
         "a credential issued by a named certifying body"),
    ],
    "christ_centered_brand": [
        ("explicit-faith-identity", re.compile(
            r"\b(christian[- ]owned|faith[- ]based|christ[- ]centered|glorify (god|christ)|honou?r(s|ing)? (god|christ|the lord|jesus)"
            r"|our faith in (jesus|christ|god)|biblical (principles|foundation|worldview|values)|kingdom (business|company)"
            r"|serve (god|christ|the lord) through|colossians 3:23|proverbs \d+:\d+|jesus christ is|god first"
            r"|faith,? family,? (and )?(service|business)|christian (school|ministry|business|company|values|education))\b", re.I),
         "the business states a Christian identity in its own words"),
    ],
    "community_fruit": [
        ("tenure-number", re.compile(
            r"\bsince\s+(18|19|20)\d\d\b|\b(?:est\.|established|founded|opened)(?:\s+[\w,]+){0,4}?\s+(18|19|20)\d\d\b"
            r"|\b(\d{1,3}|" + NUM_WORDS + r")\s*\+?\s*(years?|yrs)\b(?!\s+of\s+(\w+\s+){0,2}experience)", re.I),
         "how long the business has been rooted here, as a specific number or year"),
        ("named-giving-or-civic-role", re.compile(
            r"(?=.*(?i:\b(donat\w*|volunteer\w*|sponsor\w*|supporters?|benefits?|giv(e|ing) back|fundrais\w*|official|program|partner\w*|member)\b))"
            r"(?=.*(\b[A-Z][\w']*\s+(of\s+the\s+|for\s+|of\s+)?(Foundation|Network|Fund|Society|Association|Library|Club|Chamber|Rotary|Kiwanis"
            r"|Tots|Haven|Council|Church|Bank|Pantry|Shelter)\b|®|\bFOUNDATION\b))", re.S),
         "a named charity, program or civic body the business supports or takes part in"),
    ],
    "worker_dignity": [
        ("named-employer-award", re.compile(r"\b(best places? to work|best[- ]in[- ]state employers?|great place to work|top workplaces?|best employers?)\b", re.I),
         "a named employer award or workplace certification"),
        ("pay-or-benefit", re.compile(r"(?=.*\b(employees?|staff|team ?members?|teammates?|hiring|careers?|jobs?|positions?|full[- ]time|part[- ]time|wages?)\b)(?:.*?)(?:\$\s?\d+(\.\d+)?\s*(/|per\s*)(hour|hr)\b|\bstarting (pay|wage)\b|\b401\s?\(?k\)?|\bhealth (insurance|benefits)\b"
                                      r"|\bpaid (time off|holidays?|leave)\b|\btuition (assistance|reimbursement)\b|\bemployee[- ]owned\b|\besop\b|\bprofit[- ]sharing\b)", re.I | re.S),
         "a stated wage or a named employee benefit"),
        ("staff-policy-with-number", re.compile(
            r"(?=.*\b(our (employees|staff|team|crew|workers)|teammates|team members)\b)(?=.*\b(\d+|" + NUM_WORDS + r")\b)"
            r"(?=.*\b(closed?|closes|off|time|leave|holidays?|pay|paid|hours)\b)", re.I | re.S),
         "a staff policy stated with a specific number (days off, closures, pay)"),
    ],
    "ownership": [
        ("owner-named", re.compile(r"\b(owner|owners|owned|founder|founded|co-founder|president|proprietor|operated|ceo)\b"
                                   r"[^.]{0,40}\b[A-Z][a-z]+\s+(?:[A-Z]\.\s+)?[A-Z][a-z]+|\b[A-Z][a-z]+\s+(?:[A-Z]\.\s+)?[A-Z][a-z]+,?\s+"
                                   r"(?:is\s+)?(?:the\s+)?(owner|founder|co-founder|president|proprietor|ceo)\b"),
         "the owner or operator named"),
    ],
    "digital_integrity": [
        ("contact-printed", re.compile(r"(?<!\d)\(?[2-9]\d{2}\)?[\s.\-]\d{3}[\s.\-]\d{4}(?!\d)|\b\d{2,6}\s+[A-Z][a-z]+(\s+[A-Z][a-z]+)*\s+"
                                       r"(St|Street|Rd|Road|Ave|Avenue|Blvd|Boulevard|Hwy|Highway|Pkwy|Parkway|Dr|Drive|Ln|Lane|Ct|Court|Pike|Way|Plank)\b"),
         "a working phone number or street address printed on the business's own site"),
    ],
}
# A hard price signal (a currency amount, "% off", a discount) means the quote is a price line. It can
# never count, except where the factor's own evidence type is itself a money figure (a wage, a bond or
# insurance amount). This is the Principal's 12-07 ruling: "a price is not proof of integrity".
HARD_PRICE = re.compile(r"\$\s?\d|\b\d+\s?%\s*off\b|\bdiscount\w*", re.I)
MONEY_NATIVE = {"pay-or-benefit", "bond-insurance-amount"}
# a warranty only counts when it is written, or carries a term or a named programme
WARRANTY_TERM = re.compile(r"\bwritten\b|\blifetime\b|\blife of\b|\b\d[\d,]*\s*[- ]?\s*(years?|yrs?|months?|mos?|days?|miles?)\b|\b\d+\s*/\s*\d+\b|\b2-10\b", re.I)

# ── weak kinds (labels for what a quote is when it is not evidence) ─────────────────────────────
WEAK = [
    ("price", re.compile(r"\$\s?\d|\b\d+\s?%\s*off\b|\b(price[sd]?|pricing|fees?|costs?|discount\w*|per bag|/bag)\b", re.I),
     "a price, fee, offer or discount says what something costs, not whether the factor passes"),
    ("hours", re.compile(r"\b(mon|tue|wed|thu|fri|sat|sun)[a-z]*\b[^.]{0,30}\b\d{1,2}(:\d\d)?\s*(am|pm)\b|\b(open|closed)\b[^.]{0,20}\b(daily|24 hours|\d{1,2}\s*(am|pm))\b", re.I),
     "opening hours say when the doors are open, not whether the factor passes"),
    ("unnumbered-license-claim", re.compile(r"\b(licensed|bonded|insured)\b", re.I),
     "a license claim with no number cannot be checked (same ruling as the full review)"),
    ("customer-review", re.compile(r"\b(I|I'm|I’m|I've|I’ve|me|my)\b|\bhighly recommend|\bthis place\b|\b(they|their)\b|\b(the )?staff (was|were|is|are)\b|\bour server\b", re.I),
     "a customer's review is one person's opinion, not a checkable fact"),
    ("product-list", re.compile(r"^[^.!?]*?\b\w+(\s\w+){0,2},\s*\w+(\s\w+){0,2},\s*(and\s+)?\w+(\s\w+){0,3}[^.!?]*[.!?]?\s*$", re.I),
     "a list of products, services or topics describes the offer, not the factor"),
]
HEADING_WORDS = 6


def _is_heading(q: str) -> bool:
    words = q.split()
    if not (1 <= len(words) <= HEADING_WORDS) or q.rstrip().endswith((".", "!", "?")):
        return False
    return all(w[:1].isupper() or not w[:1].isalpha() or w.lower() in ("of", "the", "and", "for", "in", "to", "a", "&") for w in words)


def evidence_types(factor: str, quote: str) -> list[str]:
    out = []
    for kind, rx, _ in EVIDENCE.get(factor, []):
        if not rx.search(quote):
            continue
        if kind == "warranty-term" and not WARRANTY_TERM.search(quote):
            continue
        out.append(kind)
    if HARD_PRICE.search(quote):
        out = [k for k in out if k in MONEY_NATIVE]
    return out


def weak_kind(quote: str) -> tuple[str, str]:
    for kind, rx, why in WEAK:
        if rx.search(quote):
            return kind, why
    if _is_heading(quote):
        return "heading", "a heading or label names a topic; it is not the evidence"
    return "bare-claim", "a self-description or slogan with no checkable fact"


def classify(factor: str, quote: str) -> dict:
    q = re.sub(r"\s+", " ", str(quote or "")).strip()
    if not q:
        return {"verdict": "weak", "kind": "no-quote", "why": "no quote on file"}
    if factor not in EVIDENCE:
        return {"verdict": "weak", "kind": "no-rule",
                "why": f"the published rubric gives no quote rule that can move {factor} to Green"}
    mine = evidence_types(factor, q)
    if mine:
        why = next(w for k, _, w in EVIDENCE[factor] if k == mine[0])
        return {"verdict": "sound", "kind": mine[0], "why": why}
    for other in EVIDENCE:
        if other != factor and evidence_types(other, q):
            return {"verdict": "wrong_factor", "kind": f"{other}:{evidence_types(other, q)[0]}",
                    "why": f"real evidence, but it answers the {other.replace('_', ' ')} question, not {factor.replace('_', ' ')}"}
    kind, why = weak_kind(q)
    return {"verdict": "weak", "kind": kind, "why": why}


def counts(factor: str, quote: str) -> bool:
    return classify(factor, quote)["verdict"] == "sound"
