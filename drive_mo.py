#!/usr/bin/env python3
from bank_state_leg_source import load_dossier, add_state_chamber, write_dossier
import json

d = load_dossier(); d['records'] = {}
senate = [
    "doug-beck", "nick-schroer", "karla-may", "mike-bernskoetter", "mike-cierpiot",
    "barbara-washington", "rusty-black", "david-gregory", "justin-brown",
    "cindy-olaughlin", "stephen-webber", "curtis-trent", "kurtis-gregory",
    "adam-schnelting", "jason-bean", "jamie-burger", "sandy-crawford",
    "mike-moon", "lincoln-hough", "rick-brattin", "jill-carter", "brad-hudson",
    "tony-luetkemeyer",
]
added = add_state_chamber(d, "MO", "https://ballotpedia.org/Missouri_State_Senate", senate,
                           " (State Senate)")
print(f"MO Senate: added {len(added)} (excluded travis-fitzwater — not found)")
with open("refinements/mo-leg-bank.json", "w") as f:
    json.dump(d, f, indent=1)
