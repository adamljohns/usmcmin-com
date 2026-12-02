#!/usr/bin/env python3
from bank_state_leg_source import load_dossier, add_state_chamber, write_dossier
import json

d = load_dossier(); d['records'] = {}

senate = [
    "monica-martinez", "james-sanders-jr", "michael-gianaris", "jessica-ramos",
    "leroy-comrie", "joseph-addabbo-jr", "john-liu", "julia-salazar",
    "roxanne-persaud", "kevin-parker", "sam-sutton", "jessica-scarcella-spanton",
    "jabari-brisport", "andrew-gounardes", "brian-p-kavanagh", "liz-krueger",
    "jose-m-serrano", "cordell-cleare", "robert-jackson", "gustavo-rivera",
    "nathalia-fernandez", "jamaal-bailey", "peter-harckham", "michelle-hinchey",
    "james-skoufis", "patricia-fahy", "erik-bottcher", "rachel-may",
    "kristen-gonzalez", "jeremy-zellner", "april-baskin",
]
added = add_state_chamber(d, "NY", "https://ballotpedia.org/New_York_State_Senate", senate,
                           " (State Senate)")
print(f"NY Senate: added {len(added)} (excluded luis-r-sepulveda, chris-ryan — not found)")

house = ["alec-brook-krasny"]
added2 = add_state_chamber(d, "NY", "https://ballotpedia.org/New_York_State_Assembly", house,
                            " (State Assembly)")
print(f"NY Assembly: added {len(added2)} (excluded jessica-gonzalez-rojas — not found)")

with open("refinements/ny-leg-bank.json", "w") as f:
    json.dump(d, f, indent=1)
print("total:", len(d['records']))
