#!/usr/bin/env python3
from bank_state_leg_source import load_dossier, add_state_chamber, write_dossier
import json

d = load_dossier(); d['records'] = {}

vt_sen = [
    "christopher-mattos", "thomas-chittenden", "virginia-v-lyons",
    "kesha-ram-hinsdale", "russ-ingalls", "randy-brock", "robert-norris",
    "patrick-brennan", "richard-a-westman", "john-benson",
]
add_state_chamber(d, "VT", "https://ballotpedia.org/Vermont_State_Senate", vt_sen, " (State Senate)")

vt_house = [
    "tiff-bluemle", "brian-cina", "troy-headrick", "wendy-critchlow",
    "jed-lipsky", "anne-donahue", "tom-stevens", "zon-eastes",
    "laura-sibilia", "vl-coffin",
]
add_state_chamber(d, "VT", "https://ballotpedia.org/Vermont_House_of_Representatives", vt_house, " (House of Representatives)")
print("VT:", len(vt_sen) + len(vt_house))

ms_sen = [
    "theresa-gillespie-isom", "hob-bryan", "reginald-jackson", "derrick-simmons",
    "sarita-simmons", "angela-turner-ford", "bradford-blackmon", "joseph-c-thomas",
    "justin-pope", "kamesha-mumford", "hillman-terome-frazier", "sollie-norwood",
    "david-blount", "rod-hickman", "albert-butler", "gary-brumfield", "johnny-dupree",
]
add_state_chamber(d, "MS", "https://ballotpedia.org/Mississippi_State_Senate", ms_sen, " (State Senate)")
ms_house = ["angela-cockerham"]
add_state_chamber(d, "MS", "https://ballotpedia.org/Angela_Cockerham", ms_house,
                   " (own Ballotpedia bio page, confirmed current via 2026 legislative session activity)")
print("MS: added", len(ms_sen) + len(ms_house), "(excluded juan-barnett — not found)")

de_sen = [
    "dan-cruce", "darius-j-brown", "elizabeth-lockman", "russ-huxtable",
    "spiros-mantzavinos", "david-sokola", "jack-walsh", "stephanie-hansen",
    "bryan-townsend", "nicole-poore", "marie-pinkney", "kyra-hoffner",
    "david-g-lawson", "w-charles-paradee", "david-l-wilson", "gerald-hocker",
]
add_state_chamber(d, "DE", "https://ballotpedia.org/Delaware_State_Senate", de_sen, " (State Senate)")
de_house = ["melanie-levin"]
add_state_chamber(d, "DE", "https://ballotpedia.org/Melanie_Levin", de_house,
                   " (own Ballotpedia bio page, confirmed current DE House member via 2026 bill co-sponsorship record)")
print("DE: added", len(de_sen) + len(de_house), "(excluded ray-seigfried, franklin-cooke-jr — not cleanly confirmed current)")

with open("refinements/vt-ms-de-leg-bank.json", "w") as f:
    json.dump(d, f, indent=1)
print("TOTAL:", len(d['records']))
