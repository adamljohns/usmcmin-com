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

print(f"\n{'ALL PASS' if not fails else f'{fails} FAIL'}")
sys.exit(1 if fails else 0)
