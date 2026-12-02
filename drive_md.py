#!/usr/bin/env python3
from bank_state_leg_source import load_dossier, add_state_chamber, write_dossier
import json, sys

d = load_dossier()
d['records'] = {}  # fresh file per call

senate = [
    "paul-d-corderman", "karen-lewis-young", "william-g-folden", "johnny-ray-salling",
    "jb-jennings", "carl-jackson", "katie-fry-hester", "benjamin-brooks",
    "shelly-hettleman", "guy-guzzone", "craig-j-zucker", "brian-j-feldman",
    "cheryl-c-kagan", "jeff-waldstreicher", "william-c-smith-jr", "jim-rosapepe",
    "alonzo-t-washington", "ron-watson", "joanne-c-benson", "nick-charles",
    "c-anthony-muse", "kevin-m-harris", "jack-bailey", "bryan-w-simonaire",
    "dawn-gile", "jason-c-gallion", "stephen-s-hershey-jr", "johnny-mautz",
    "mary-beth-carozza", "nancy-j-king", "antonio-hayes", "dalya-attar",
    "chris-west", "mary-washington", "charles-e-sydnor-iii", "cory-v-mccray",
    "bill-ferguson", "malcolm-augustine",
]
added = add_state_chamber(d, "MD", "https://ballotpedia.org/Maryland_State_Senate", senate,
                           " (State Senate)")
print(f"MD Senate: added {len(added)}")
with open("refinements/md-senate-bank.json", "w") as f:
    json.dump(d, f, indent=1)

d2 = load_dossier(); d2['records'] = {}
delegates = ["robin-grammer-jr", "joseline-pena-melnyk", "marvin-e-holmes-jr",
             "andre-johnson-jr", "frank-m-conaway-jr"]
added2 = add_state_chamber(d2, "MD", "https://ballotpedia.org/Maryland_House_of_Delegates", delegates,
                            " (House of Delegates)")
print(f"MD Delegates: added {len(added2)}")
with open("refinements/md-delegates-bank.json", "w") as f:
    json.dump(d2, f, indent=1)
