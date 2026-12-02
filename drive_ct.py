#!/usr/bin/env python3
from bank_state_leg_source import load_dossier, add_state_chamber, write_dossier
import json

d = load_dossier(); d['records'] = {}

senate = [
    "john-fonfara", "douglas-mccrory", "md-rahman", "derek-slap", "rick-lopes",
    "john-kissel", "matthew-lesser", "gary-winfield", "martin-looney",
    "christine-cohen", "jan-hochadel", "james-maroney", "joan-hartley",
    "rob-sampson", "jorge-cabrera", "heather-somers", "catherine-osten",
    "martha-marx", "jason-perillo", "sujata-gadkar-wilcox", "herron-gaston",
    "julie-kushner", "tony-hwang", "mae-flexer", "stephen-harding",
    "henri-martin", "eric-berthel", "paul-cicarella", "jeff-gordon",
]
added = add_state_chamber(d, "CT", "https://ballotpedia.org/Connecticut_State_Senate", senate,
                           " (State Senate)")
print(f"CT Senate: added {len(added)}")

house = [
    "julio-concepcion", "bobby-gibson", "eleni-kavros-degraw", "devin-carney",
    "iris-sanchez", "david-defronzo", "amy-morrin-bello", "donna-veach",
    "christie-carpino", "brandon-chafee", "anthony-nolan", "dan-gaiewski",
]
added2 = add_state_chamber(d, "CT", "https://ballotpedia.org/Connecticut_House_of_Representatives", house,
                            " (House of Representatives)")
print(f"CT House: added {len(added2)} (excluded patricia-billie-miller, james-sanchez — not found on current roster)")

with open("refinements/ct-leg-bank.json", "w") as f:
    json.dump(d, f, indent=1)
print("total:", len(d['records']))
