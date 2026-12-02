#!/usr/bin/env python3
"""
bank_state_leg_source.py — Night mill W1 pass 3 (CID MBP-1201-MILL-W1).

Reusable helper: given a list of (slug, state) pairs already name+party
cross-checked against one official state-legislature chamber roster page,
write a refine-records.py dossier banking that ONE roster URL as a new
source class (no evidence), same pattern as the VA Sheriffs' Association
source-bank. Appends to a single running dossier file so one state's
command can be composed with the next before applying.

Usage (import as a module from a small per-state driver script):
    from bank_state_leg_source import add_records, write_dossier
"""
import json
import os

TODAY = '2026-12-01'
CID = 'CID MBP-1201-MILL-W1'

OUT = os.path.join(os.path.dirname(__file__), 'refinements', 'state-leg-source-bank-2026-12-01.json')


def load_dossier():
    if os.path.exists(OUT):
        return json.load(open(OUT))
    return {
        "_meta": {
            "author": "max-night-mill-w1",
            "date": TODAY,
            "note": (f"{CID} — bank each state legislature's OFFICIAL member roster page as a "
                     f"genuinely new source class for struck-out (grind_strikes=3) state "
                     f"legislator records. Every name+party cross-checked against the roster "
                     f"before banking; any mismatch skipped, not guessed. No evidence scored; "
                     f"confidence explicitly restated as roster_verified."),
        },
        "reset_unspecified": False,
        "records": {},
    }


def add_state_chamber(dossier, state, roster_url, members, note_suffix=""):
    """members: list of (slug,) — already matched against the roster by the caller."""
    added = []
    for slug in members:
        key = f"{slug}@{state}"
        dossier["records"][key] = {
            "profile": {
                "confidence": "roster_verified",
                "campaign_website": roster_url,
                "source_discovered_date": TODAY,
                "grind_strikes": 0,
                "confidence_note": (f"{TODAY} — new source class banked (official {state} legislature "
                                     f"member roster{note_suffix}), previously none on file. Night Mill "
                                     f"W1 ({CID}). No evidence scored; eligible for the next grind pass."),
            },
            "sources_add": [roster_url],
        }
        added.append(slug)
    return added


def write_dossier(dossier):
    with open(OUT, 'w') as f:
        json.dump(dossier, f, indent=1)
    print(f"Wrote {OUT} with {len(dossier['records'])} total records.")
