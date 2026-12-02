#!/usr/bin/env python3
from bank_state_leg_source import load_dossier, add_state_chamber, write_dossier
import json

d = load_dossier(); d['records'] = {}
senate = [
    "john-burzichelli", "paul-d-moriarty", "nilsa-cruz-perez", "james-beach",
    "troy-singleton", "vin-gopal", "linda-r-greenstein", "shirley-turner",
    "andrew-zwicker", "bob-smith", "patrick-j-diegnan", "joe-f-vitale",
    "joseph-cryan", "nicholas-scutari", "john-f-mckeon", "renee-burgess",
    "teresa-ruiz", "angela-v-mcknight", "raj-mukherji", "brian-p-stack",
    "britnee-timberlake", "benjie-wimberly", "paul-sarlo", "gordon-m-johnson",
    "joseph-lagana",
]
added = add_state_chamber(d, "NJ", "https://ballotpedia.org/New_Jersey_State_Senate", senate,
                           " (State Senate)")
print(f"NJ Senate: added {len(added)}")
with open("refinements/nj-leg-bank.json", "w") as f:
    json.dump(d, f, indent=1)
