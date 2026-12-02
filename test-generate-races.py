#!/usr/bin/env python3
"""test-generate-races.py — regression guard for generate-races.py's race
outcome rendering. No network, no data writes.

Reproduces CID MBP-1202-SCRUB-COM (2026-12-02): generate-races.py had not
been re-run since 2026-10-04 (before the Nov 3, 2026 general), and had no
label at all for candidacy_status "won" — so every one of the 13 race pages
kept presenting decided races as upcoming ("seeking reelection", no winner
badge) for a full month after the election. This guards the fix: a race
whose general_date has passed must never render pre-election framing, must
show an explicit winner only when the scorecard explicitly says "won", and
must never guess a winner from who lost.

    python3 test-generate-races.py

Exit 0 = all pass. Exit 1 = at least one invariant broken (details printed).
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("gr", HERE / "generate-races.py")
gr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gr)

import re


def has_status_banner(html: str) -> bool:
    """True only if an actual <p class="race-status ..."> element is
    present — the class name alone also appears in every page's embedded
    CSS, so a naive substring check would false-positive on every page."""
    return bool(re.search(r'<p class="race-status\b', html))


fails = 0


def check(name, cond, detail=""):
    global fails
    print(("PASS " if cond else "FAIL ") + name + (f" — {detail}" if detail and not cond else ""))
    fails += 0 if cond else 1


def cand(slug, name, party, status):
    return {"slug": slug, "name": name, "party": party, "candidacy_status": status,
            "state": "VA", "scores": {}}


# --- A decided race (one explicit "won") renders Decided, not upcoming ---
race = {
    "state": "VA",
    "general_date": "2026-11-03",  # in the past relative to any real run date
    "incumbent": "a-incumbent",
    "candidates_by_party": {"D": ["a-winner"], "R": ["a-loser"]},
}
index = {
    ("VA", "a-winner"): cand("a-winner", "Winnie Winner", "D", "won"),
    ("VA", "a-loser"): cand("a-loser", "Larry Loser", "R", "lost"),
}
outcome = gr.race_decided(race, index, "VA")
check("decided race finds the explicit winner",
      outcome["winner"] is not None and outcome["winner"]["slug"] == "a-winner")
check("decided race does not flag multiple winners", not outcome["multiple_winners"])

html = gr.render_race_page("test-decided", race, index, [])
check("decided race page shows a Decided banner", has_status_banner(html) and "race-status-decided" in html)
check("decided race page never says 'seeking'", "seeking" not in html.lower())
check("decided race page never says 'upcoming'", "upcoming" not in html.lower())
check("winner's row carries a Won badge", "Won" in html.split('href="../candidates/va/a-winner.html"')[1][:400])

# --- Never infer a winner from a loser: only a loser on record, no "won" row ---
race_no_winner = {
    "state": "VA",
    "general_date": "2026-11-03",
    "incumbent": "b-incumbent",
    "candidates_by_party": {"D": ["b-loser"]},
}
index_no_winner = {
    ("VA", "b-loser"): cand("b-loser", "Larry Loser Two", "D", "lost"),
}
outcome2 = gr.race_decided(race_no_winner, index_no_winner, "VA")
check("no explicit 'won' row -> no inferred winner", outcome2["winner"] is None)
check("past general date with no winner -> general_past flag set", outcome2["general_past"])

html2 = gr.render_race_page("test-no-winner", race_no_winner, index_no_winner, [])
check("unresolved-but-past race says result not recorded, not upcoming",
      "Result not yet recorded" in html2)
check("unresolved-but-past race never says 'seeking'", "seeking" not in html2.lower())

# --- A future race is untouched (no decided/pending banner at all) ---
race_future = {
    "state": "VA",
    "general_date": "2099-11-03",
    "incumbent": "c-incumbent",
    "candidates_by_party": {"D": ["c-incumbent"]},
}
index_future = {
    ("VA", "c-incumbent"): cand("c-incumbent", "Future Candidate", "D", "incumbent_seeking_reelection"),
}
outcome3 = gr.race_decided(race_future, index_future, "VA")
check("future race: no winner, not past", outcome3["winner"] is None and not outcome3["general_past"])
html3 = gr.render_race_page("test-future", race_future, index_future, [])
check("future race gets no decided/pending banner",
      not has_status_banner(html3))

# --- Ambiguous data (two "won" rows) is flagged, not silently resolved ---
race_dup = {
    "state": "VA",
    "general_date": "2026-11-03",
    "candidates_by_party": {"D": ["d-one"], "R": ["d-two"]},
}
index_dup = {
    ("VA", "d-one"): cand("d-one", "Dup One", "D", "won"),
    ("VA", "d-two"): cand("d-two", "Dup Two", "R", "won"),
}
outcome4 = gr.race_decided(race_dup, index_dup, "VA")
check("two 'won' rows -> flagged unclear, no single winner picked",
      outcome4["winner"] is None and outcome4["multiple_winners"])

print(f"\n{'ALL PASS' if not fails else f'{fails} FAIL'}")
sys.exit(1 if fails else 0)
