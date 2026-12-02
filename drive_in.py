#!/usr/bin/env python3
from bank_state_leg_source import load_dossier, add_state_chamber, write_dossier
import json

d = load_dossier(); d['records'] = {}

# IN State Senate — 35 of 44 struck confirmed current on the Dec 1 2026
# Ballotpedia roster. 9 excluded (replaced in the Nov 3 2026 election, not
# found on the current roster, not banked under the wrong name): dan-dernulc,
# rick-niemeyer, nick-mckinley, travis-holdman, ron-alting, kyle-walker,
# eric-bassler, greg-walker, edward-clere. 2 more (andrea-hunley,
# victoria-wilburn, listed as "State Representative" in our data) were
# ambiguous on a quick check — one source referred to "Sen. Andrea Hunley" —
# left untouched rather than guessed.
senate = [
    "lonnie-randolph", "mark-spencer", "rodney-pol-jr", "ed-charbonneau",
    "brian-buchanan", "mike-bohacek", "ryan-mishler", "david-niezgodski",
    "sue-glick", "tyler-johnson", "justin-busch", "stacey-donato",
    "scott-baldwin", "spencer-deery", "brett-clark", "mike-gaskill",
    "scott-alexander", "jeff-raatz", "michael-crider", "fady-qaddoura",
    "aaron-freeman", "greg-taylor", "la-keisha-jackson", "cyndi-carrasco",
    "rodric-bray", "greg-goode", "shelli-yoder", "jean-leising",
    "randy-maxwell", "eric-koch", "chris-garten", "gary-byrne",
    "daryl-schmitt", "jim-tomes", "vaneta-becker",
]
added = add_state_chamber(d, "IN", "https://ballotpedia.org/Indiana_State_Senate", senate,
                           " (State Senate)")
print(f"IN Senate: added {len(added)} (9 excluded as replaced, 2 left ambiguous)")

with open("refinements/in-leg-bank.json", "w") as f:
    json.dump(d, f, indent=1)
