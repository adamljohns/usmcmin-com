#!/usr/bin/env python3
from bank_state_leg_source import load_dossier, add_state_chamber, write_dossier
import json

d = load_dossier(); d['records'] = {}
members = [
    "victor-rountree", "dunixi-guereca", "terrell-mckinney", "ashlei-spivey",
    "dave-wordekemper", "glen-meyer", "jared-storm", "jason-prokop",
    "dan-lonowski", "dan-quick", "fred-meyer", "paul-strommen", "bob-andersen",
]
added = add_state_chamber(d, "NE", "https://ballotpedia.org/Nebraska_State_Legislature", members,
                           " (Nebraska Legislature, unicameral)")
print(f"NE: added {len(added)}")
with open("refinements/ne-leg-bank.json", "w") as f:
    json.dump(d, f, indent=1)
