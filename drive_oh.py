#!/usr/bin/env python3
from bank_state_leg_source import load_dossier, add_state_chamber, write_dossier
import json

d = load_dossier(); d['records'] = {}
house = [
    "dontavius-l-jarrells", "meredith-r-lawson-rowe", "c-allison-russo",
    "crystal-lett", "tristan-rader", "michael-d-dovilla",
]
added = add_state_chamber(d, "OH", "https://ballotpedia.org/Ohio_House_of_Representatives", house,
                           " (House of Representatives)")
print(f"OH House: added {len(added)}")
with open("refinements/oh-leg-bank.json", "w") as f:
    json.dump(d, f, indent=1)
