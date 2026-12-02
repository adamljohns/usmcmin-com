#!/usr/bin/env python3
from bank_state_leg_source import load_dossier, add_state_chamber, write_dossier
import json

d = load_dossier(); d['records'] = {}
senate = ["shane-morigeau"]
added = add_state_chamber(d, "MT", "https://ballotpedia.org/Montana_State_Senate", senate,
                           " (State Senate)")
print(f"MT Senate: added {len(added)}")

house = [
    "tom-millett", "lyn-bennet", "braxton-mitchell", "amy-regier", "steven-kelly",
    "tracy-sharp", "greg-kmetz", "shane-klakken", "denise-baum", "denise-joy",
    "jodee-etchart", "lee-deming", "alanah-griffith", "jedediah-hinkle",
    "caleb-hinkle", "greg-overstreet", "zooey-zephyr", "melody-cunningham",
    "tom-france", "sj-howell",
]
added2 = add_state_chamber(d, "MT", "https://ballotpedia.org/Montana_House_of_Representatives", house,
                            " (House of Representatives)")
print(f"MT House: added {len(added2)}")
with open("refinements/mt-leg-bank.json", "w") as f:
    json.dump(d, f, indent=1)
print("total:", len(d['records']))
