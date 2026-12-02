#!/usr/bin/env python3
"""Offline tests for local-commerce-extract.py. No network, no data writes.

Reproduces CID MBP-1201-MILL-W2 (2026-12-01): qwen3.6-35b-a3b is a reasoning model whose
hidden reasoning_content is billed against the same max_tokens budget as the visible
content. On real pages this silently truncated content to "" with finish_reason="length"
while the model was still mid-reasoning -- never a legitimate [] "nothing fits" answer.
local-commerce-extract.py's old chat() read only message["content"] and treated the empty
string as "no findings", driving the lane's verified-finding count toward zero even though
the business pool (828 eligible that night) was nowhere near exhausted.

  python3 fxbg/commerce/scripts/test-local-commerce-extract.py
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("lce", HERE / "local-commerce-extract.py")
lce = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lce)

fails = 0


def check(name, cond):
    global fails
    print(("PASS " if cond else "FAIL ") + name)
    fails += 0 if cond else 1


def fake_response(payload: dict):
    class _Resp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return json.dumps(payload).encode()

    return _Resp()


TRUNCATED = {
    "choices": [{
        "finish_reason": "length",
        "message": {"role": "assistant", "content": "", "reasoning_content": "...still thinking..."},
    }],
    "usage": {"completion_tokens": 3000, "completion_tokens_details": {"reasoning_tokens": 2904}},
}
COMPLETE_EMPTY = {
    "choices": [{
        "finish_reason": "stop",
        "message": {"role": "assistant", "content": "[]"},
    }],
}
COMPLETE_FINDING = {
    "choices": [{
        "finish_reason": "stop",
        "message": {
            "role": "assistant",
            "content": '[{"factor":"christ_centered_brand","band":"green","quote":"Christ-centered from day one","note":"n"}]',
        },
    }],
}

# ── 1. the actual 2026-12-01 failure: finish_reason=length + empty content must NOT be
#    treated as a final [] answer. chat() must retry at a larger budget and recover the
#    real answer the model would have given with room to finish reasoning.
calls = []


def two_step_urlopen(req, timeout=None, context=None):
    calls.append(json.loads(req.data)["max_tokens"])
    payload = TRUNCATED if len(calls) == 1 else COMPLETE_EMPTY
    return fake_response(payload)


with mock.patch.object(lce.urllib.request, "urlopen", side_effect=two_step_urlopen):
    calls.clear()
    out = lce.chat("http://x", "qwen", "u", max_tokens=3000)
check("truncated-empty retries once at a bigger budget", calls == [3000, 6000])
check("retry recovers the real (here: clean []) answer instead of staying truncated", out == "[]")

# ── 2. a genuinely complete, non-empty answer must NOT trigger a wasted retry call ──
single_call = []


def one_step_urlopen(req, timeout=None, context=None):
    single_call.append(json.loads(req.data)["max_tokens"])
    return fake_response(COMPLETE_FINDING)


with mock.patch.object(lce.urllib.request, "urlopen", side_effect=one_step_urlopen):
    single_call.clear()
    out2 = lce.chat("http://x", "qwen", "u", max_tokens=9000)
check("a clean finish_reason=stop answer makes exactly one call", single_call == [9000])
check("content passed through unchanged", "Christ-centered" in out2)

# ── 3. default budget raised well above the empirically observed truncation point ──
check("default max_tokens >= 6000 (empirically proven threshold on 2026-12-01)",
      lce.chat.__defaults__[0] >= 6000)

# ── 4. end-to-end: process_one on a page whose first LLM call truncates empty must still
#    surface the verified finding once the retry succeeds, not silently return [] ──
FINDING_FOR_PROCESS_ONE = {
    "choices": [{
        "finish_reason": "stop",
        "message": {
            "role": "assistant",
            "content": '[{"factor":"christ_centered_brand","band":"green",'
                        '"quote":"Christ-centered from day one","note":"n"}]',
        },
    }],
}
p1_calls = []


def process_one_urlopen(req, timeout=None, context=None):
    p1_calls.append(json.loads(req.data)["max_tokens"])
    payload = TRUNCATED if len(p1_calls) == 1 else FINDING_FOR_PROCESS_ONE
    return fake_response(payload)


item = {
    "slug": "example-biz",
    "name": "Example Biz",
    "web": "https://example.test/",
    "gray_factors": ["christ_centered_brand"],
}
with mock.patch.object(lce, "fetch", return_value="<html><body>" + ("Christ-centered from day one. " * 5) + "</body></html>"):
    with mock.patch.object(lce.urllib.request, "urlopen", side_effect=process_one_urlopen):
        p1_calls.clear()
        result = lce.process_one("http://x", "qwen", None, item, cross=False)
check("process_one surfaces the finding the retry recovered (not a false zero)",
      len(result.get("findings") or []) == 1 and result["findings"][0]["quote"] == "Christ-centered from day one")

# ── 5. CID MBP-1202-COMQA regression: slogans/titles that scored green overnight on
#    2026-12-01 must be mechanically rejected, and a real mission-statement quote (kept by
#    Max on the same date) must NOT be caught by the same heuristic ──
REJECTED_SLOGANS = [
    ("Unwavering Stewardship", "financial_integrity — self-description, not a fact"),
    ("honest and reputable", "financial_integrity — bare value words"),
    ("A culture that feels like family — welcoming, supportive, and empowering.",
     "worker_dignity — value words, no checkable fact"),
    ("Non-Discrimination Policy", "worker_dignity — a policy's own title, not its content"),
]
for quote, label in REJECTED_SLOGANS:
    check(f"mechanical reject: {label}", lce.is_title_or_value_phrase(quote))

# The fifth real regression quote, "OUR CREW. OUR FAMILY. We love our crew. Get to meet the
# skilled hands behind our handcrafted food." (worker_dignity), is a multi-sentence
# self-praise passage with content words (crew, skilled, hands, handcrafted, food) outside
# the stock slogan list -- the mechanical heuristic deliberately does not reach this shape,
# since over-fitting it risks catching real evidence sentences too. It is covered instead
# by the tightened SYSTEM/CROSS_SYSTEM prompt wording and proven against the real model in
# the live run (step 5 of CID MBP-1202-COMQA), not by this offline unit test.
check("mechanical check does not over-reach onto a multi-sentence passage (by design)",
      not lce.is_title_or_value_phrase(
          "OUR CREW. OUR FAMILY. We love our crew. Get to meet the skilled hands behind "
          "our handcrafted food."))

KEPT_REAL_QUOTES = [
    ("To provide access to healthy foods for all and enhance the quality of life in our "
     "community.", "community_fruit — Fredericksburg Food Co-op, kept 2026-12-02"),
    ("Licensed, bonded, and insured contractor since 1998, VA license #2705-123456.",
     "financial_integrity — real license number, a clear positive"),
    ("Christian-owned and operated, we exist to glorify Christ in every job we do.",
     "christ_centered_brand — explicit statement of faith, a clear positive"),
    ("A portion of every sale supports the Fredericksburg Area Food Bank.",
     "community_fruit — named local partner/program, a clear positive"),
    ("FDIC Coverage", "financial_integrity — named regulator; short/title-case but still a "
     "real checkable signal, must not be swept up by the heading heuristic"),
]
for quote, label in KEPT_REAL_QUOTES:
    check(f"mechanical check leaves real evidence alone: {label}", not lce.is_title_or_value_phrase(quote))

# ── 6. the prompts actually carry the same tightened standard to both passes ──
check("SYSTEM states slogans/titles/self-praise are NOT evidence",
      "NOT evidence" in lce.SYSTEM and "Slogans" in lce.SYSTEM)
check("CROSS_SYSTEM carries the identical CHECKABLE/NOT-CHECKABLE standard as SYSTEM",
      lce.FACTOR_RULES in lce.CROSS_SYSTEM and lce.FACTOR_RULES in lce.SYSTEM)

# ── 7. end-to-end: process_one must drop a slogan finding even when the model proposes it
#    with high confidence and verbatim-matches the page, with no cross-check model at all
#    (reproduces the exact 2026-12-01 shape: cross=True but no gemma model loaded) ──
SLOGAN_FINDING = {
    "choices": [{
        "finish_reason": "stop",
        "message": {
            "role": "assistant",
            "content": '[{"factor":"financial_integrity","band":"green",'
                        '"quote":"Unwavering Stewardship","note":"n"}]',
        },
    }],
}
slogan_item = {
    "slug": "regression-biz",
    "name": "Regression Biz",
    "web": "https://regression.test/",
    "gray_factors": ["financial_integrity"],
}
with mock.patch.object(lce, "fetch",
                        return_value="<html><body>Our values: Unwavering Stewardship. "
                                     "We serve Fredericksburg with pride and dedication "
                                     "to this community every single day.</body></html>"):
    with mock.patch.object(lce.urllib.request, "urlopen", return_value=fake_response(SLOGAN_FINDING)):
        slogan_result = lce.process_one("http://x", "qwen", None, slogan_item, cross=True)
check("process_one drops a slogan finding even though it verbatim-matches the page",
      slogan_result.get("findings") == [])

# ── 8. end-to-end positive: a real checkable quote the model proposes still comes through ──
REAL_FINDING = {
    "choices": [{
        "finish_reason": "stop",
        "message": {
            "role": "assistant",
            "content": '[{"factor":"financial_integrity","band":"green",'
                        '"quote":"Licensed, bonded, and insured contractor since 1998, '
                        'VA license #2705-123456.","note":"n"}]',
        },
    }],
}
real_item = {
    "slug": "real-biz",
    "name": "Real Biz",
    "web": "https://real.test/",
    "gray_factors": ["financial_integrity"],
}
with mock.patch.object(lce, "fetch",
                        return_value="<html><body>Licensed, bonded, and insured contractor "
                                     "since 1998, VA license #2705-123456. Serving "
                                     "Fredericksburg and Stafford County.</body></html>"):
    with mock.patch.object(lce.urllib.request, "urlopen", return_value=fake_response(REAL_FINDING)):
        real_result = lce.process_one("http://x", "qwen", None, real_item, cross=False)
check("process_one keeps a real checkable finding",
      len(real_result.get("findings") or []) == 1
      and real_result["findings"][0]["quote"].startswith("Licensed, bonded"))

print(f"\n{'ALL PASS' if not fails else f'{fails} FAIL'}")
sys.exit(1 if fails else 0)
