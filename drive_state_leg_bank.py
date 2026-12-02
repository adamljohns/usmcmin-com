#!/usr/bin/env python3
"""Driver: accumulate per-state additions into the running dossier."""
from bank_state_leg_source import load_dossier, add_state_chamber, write_dossier

d = load_dossier()

# CA State Senate — https://www.senate.ca.gov/senators — all 28 name+party-verified
# against the Dec 1 2026 fetch of that one roster page.
ca = [
    "christopher-cabaldon", "marie-alvarado-gil", "roger-niello", "jesse-arreguín",
    "aisha-wahab", "shannon-grove", "josh-becker", "anna-caballero", "dave-cortese",
    "melissa-hurtado", "john-laird", "caroline-menjivar", "monique-limon", "susan-rubio",
    "suzette-martinez-valladares", "ben-allen", "sasha-renee-perez", "henry-stern",
    "lola-smallwood-cuevas", "bob-archuleta", "kelly-seyarto", "lena-gonzalez",
    "tom-umberg", "laura-richardson", "tony-strickland", "steven-choi", "akilah-weber",
    "brian-jones",
]
added = add_state_chamber(d, "CA", "https://www.senate.ca.gov/senators", ca,
                           " (State Senate)")
print(f"CA: added {len(added)}")

# MN State Senate — official mnsenate.gov member pages are JS-rendered and not
# fetchable as plain HTML; used Ballotpedia's maintained MN State Senate roster
# page instead (already a recognized source class in this repo's PUBLISHER_MAP).
# All 52 name+party cross-checked against the Dec 1 2026 fetch.
mn = [
    "mark-johnson", "steve-green", "grant-hauschild", "rob-kupec", "paul-utke",
    "keri-heintzeman", "robert-farnsworth", "jen-mcewen", "jordan-rasmusson",
    "jason-rarick", "torrey-westrom", "jeff-howe", "aric-putnam", "gary-dahms",
    "andrew-lang", "glenn-gruenhagen", "nick-frentz", "john-jasinski",
    "steve-drazkowski", "bill-weber", "rich-draheim", "gene-dornink",
    "jeremy-miller", "mark-koran", "michael-holmstrom-jr", "eric-lucero",
    "michael-kreun", "karin-housley", "john-hoffman", "jim-abeler",
    "warren-limmer", "susan-pha", "mary-kunesh", "john-marty", "tou-xiong",
    "ron-latz", "amanda-hemmingsen-jaeger", "julia-coleman", "steve-cwodzinski",
    "alice-mann", "melissa-wiklund", "jim-carlson", "matt-klein", "eric-pratt",
    "zach-duckworth", "bill-lieske", "bobby-joe-champion", "omar-fateh",
    "zaynab-mohamed", "sandy-pappas", "clare-oumou-verbeten", "foung-hawj",
]
added = add_state_chamber(d, "MN", "https://ballotpedia.org/Minnesota_State_Senate", mn,
                           " (State Senate roster, via Ballotpedia — official mnsenate.gov pages are JS-rendered and did not return static HTML)")
print(f"MN: added {len(added)}")

write_dossier(d)
