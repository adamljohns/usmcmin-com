#!/usr/bin/env python3
from bank_state_leg_source import load_dossier, add_state_chamber, write_dossier
import json

d = load_dossier(); d['records'] = {}

# IL State Senate — all 49 struck except dale-fowler, who is replaced (Paul
# Jacobs took the seat June 17, 2026 per the roster) — skipped per the
# "mismatch, don't bank under the wrong name" rule.
senate = [
    "javier-cervantes", "omar-aquino", "mattie-hunter", "kimberly-lightford",
    "ram-villivalam", "robert-martwick", "mike-porfirio", "celina-villanueva",
    "robert-peters", "emil-jones-iii", "napoleon-harris-iii", "willie-preston",
    "elgie-sims-jr", "bill-cunningham", "michael-hastings", "laura-ellman",
    "cristina-castro", "suzy-glowiak-hilton", "seth-lewis", "darby-hills",
    "julie-morrison", "adriane-johnson", "mary-edly-allen", "craig-wilcox",
    "donald-dewitte", "steve-stadelman", "dave-syverson", "michael-halpin",
    "li-arellano-jr", "sue-rezin", "don-harmon", "patrick-joyce", "john-curran",
    "linda-holmes", "rachel-ventura", "sally-turner", "andrew-chesney",
    "david-koehler", "neil-anderson", "doris-turner", "meg-loughran-cappel",
    "jil-tracy", "chapin-rose", "paul-faraci", "steve-mcclure", "jason-plummer",
    "christopher-belt", "terri-bryant",
]
added = add_state_chamber(d, "IL", "https://ballotpedia.org/Illinois_State_Senate", senate,
                           " (State Senate)")
print(f"IL Senate: added {len(added)} (skipped dale-fowler — replaced by Paul Jacobs 6/17/2026)")

house = ["marcus-evans-jr"]
added2 = add_state_chamber(d, "IL", "https://ballotpedia.org/Marcus_Evans_(Illinois)", house,
                            " (sitting IL House District 33 member page)")
print(f"IL House: added {len(added2)}")

with open("refinements/il-leg-bank.json", "w") as f:
    json.dump(d, f, indent=1)
print(f"Total IL: {len(d['records'])}")
