#!/usr/bin/env python3
from bank_state_leg_source import load_dossier, add_state_chamber, write_dossier
import json

d = load_dossier(); d['records'] = {}
senate = [
    "lorraine-inouye", "joy-san-buenaventura", "dru-kanuha", "tim-richards-iii",
    "troy-hashimoto", "angus-mckelvey", "lynn-decoite", "ron-kouchi",
    "stanley-chang", "carol-fukunaga", "sharon-moriwaki", "glenn-wakai",
    "brandon-elefante", "donovan-dela-cruz", "michelle-kidani", "rachele-lamosao",
    "mike-gabbard", "samantha-decorte", "brenton-awa", "jarrett-keohokalole",
    "chris-lee",
]
added = add_state_chamber(d, "HI", "https://ballotpedia.org/Hawaii_State_Senate", senate,
                           " (State Senate)")
print(f"HI Senate: added {len(added)} (excluded les-ihara-jr, karl-rhoads, "
      f"donna-mercado-kim, kurt-fevella — not found on current roster)")

house = ["sue-l-keohokapu-lee-loy"]
added2 = add_state_chamber(d, "HI", "https://www.poliwave.com/us/live/midterms-2026/hawaii/state-house", house,
                            " (won re-election District 2, Nov 3 2026, per poliwave election results)")
print(f"HI House: added {len(added2)}")

with open("refinements/hi-leg-bank.json", "w") as f:
    json.dump(d, f, indent=1)
print("total:", len(d['records']))
