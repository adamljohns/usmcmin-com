#!/usr/bin/env python3
from bank_state_leg_source import load_dossier, add_state_chamber, write_dossier
import json

d = load_dossier(); d['records'] = {}

senate = [
    "shannon-pinto", "george-munoz", "leo-jaramillo", "roberto-gonzales",
    "pete-campos", "cindy-nava", "katy-duhigg", "linda-m-lopez",
    "debbie-omalley", "michael-padilla", "mimi-stewart", "natalie-figueroa",
    "martin-hickey", "benny-shendo", "harold-pope-jr", "linda-trujillo",
    "peter-wirth", "moe-maestas", "angel-charley", "joe-cervantes",
    "jeff-steinborn", "william-soules", "carrie-hamblen", "liz-stefanics",
]
added = add_state_chamber(d, "NM", "https://ballotpedia.org/New_Mexico_State_Senate", senate,
                           " (State Senate)")
print(f"NM Senate: added {len(added)}")

house = ["miguel-garcia", "eleanor-chavez", "diane-torres-velasquez"]
added2 = add_state_chamber(d, "NM", "https://ballotpedia.org/New_Mexico_House_of_Representatives", house,
                            " (House of Representatives)")
print(f"NM House: added {len(added2)} (excluded javier-martinez, debra-m-sarinana, "
      f"cristina-parajon — not found on current roster)")

with open("refinements/nm-leg-bank.json", "w") as f:
    json.dump(d, f, indent=1)
print("total:", len(d['records']))
