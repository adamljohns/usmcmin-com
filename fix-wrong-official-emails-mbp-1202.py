#!/usr/bin/env python3
"""build-email-fix-dossier.py — one-off dossier for MBP-1202-EMAILS.

Builds refinements/mbp-1202-wrong-official-emails.json for refine-records.py.
Two kinds of record:
  REPLACE: confirmed correct email read live today from the official's own
           government page, cited in profile.confidence_note + sources_add.
  BLANK:   confirmed wrong (belongs to a different named official), but no
           public email exists on that official's government page (PA House
           bio template only offers a "Contact Member" web form — checked a
           GOP and a Dem example, 2026-12-02) or the officeholder no longer
           holds the seat (NV: Cannizzaro resigned 2026-11-20 / seat vacant;
           Jeff Stone's district 20 seat is now held by Danielle Gallant).
Never constructs an address from a name pattern.
"""
import json

TODAY = "2026-12-02"

REPLACE = {
    # slug: (correct_email, source_url)
    "michelee-crawford": ("Shelly.Cruzcrawford@sen.state.nv.us", "https://www.leg.state.nv.us/App/Legislator/A/Senate/Current/1"),
    "edgar-flores": ("Edgar.Flores@sen.state.nv.us", "https://www.leg.state.nv.us/App/Legislator/A/Senate/Current/2"),
    "dina-neal": ("Dina.Neal@sen.state.nv.us", "https://www.leg.state.nv.us/App/Legislator/A/Senate/Current/4"),
    "carrie-buck": ("Carrie.Buck@sen.state.nv.us", "https://www.leg.state.nv.us/App/Legislator/A/Senate/Current/5"),
    "roberta-lange": ("Roberta.Lange@sen.state.nv.us", "https://www.leg.state.nv.us/App/Legislator/A/Senate/Current/7"),
    "marilyn-dondero-loop": ("Marilyn.DonderoLoop@sen.state.nv.us", "https://www.leg.state.nv.us/App/Legislator/A/Senate/Current/8"),
    "melanie-scheible": ("Melanie.Scheible@sen.state.nv.us", "https://www.leg.state.nv.us/App/Legislator/A/Senate/Current/9"),
    "fabian-donate": ("Fabian.Donate@sen.state.nv.us", "https://www.leg.state.nv.us/App/Legislator/A/Senate/Current/10"),
    "lori-rogich": ("Lori.Rogich@sen.state.nv.us", "https://www.leg.state.nv.us/App/Legislator/A/Senate/Current/11"),
    "skip-daly": ("Skip.Daly@sen.state.nv.us", "https://www.leg.state.nv.us/App/Legislator/A/Senate/Current/13"),
    "ira-hansen": ("Ira.Hansen@sen.state.nv.us", "https://www.leg.state.nv.us/App/Legislator/A/Senate/Current/14"),
    "angie-taylor": ("Angela.Taylor@sen.state.nv.us", "https://www.leg.state.nv.us/App/Legislator/A/Senate/Current/15"),
    "robin-titus": ("Robin.Titus@sen.state.nv.us", "https://www.leg.state.nv.us/App/Legislator/A/Senate/Current/17"),
    "john-steinbeck": ("John.Steinbeck@sen.state.nv.us", "https://www.leg.state.nv.us/App/Legislator/A/Senate/Current/18"),
    "john-ellison": ("John.Ellison@sen.state.nv.us", "https://www.leg.state.nv.us/App/Legislator/A/Senate/Current/19"),
    "james-ohrenschall": ("James.Ohrenschall@sen.state.nv.us", "https://www.leg.state.nv.us/App/Legislator/A/Senate/Current/21"),
    "chris-larson": ("Sen.Larson@legis.wisconsin.gov", "https://docs.legis.wisconsin.gov/2025/legislators/senate"),
    "jodi-habush-sinykin": ("Sen.HabushSinykin@legis.wisconsin.gov", "https://docs.legis.wisconsin.gov/2025/legislators/senate"),
    "devin-lemahieu": ("Sen.LeMahieu@legis.wisconsin.gov", "https://docs.legis.wisconsin.gov/2025/legislators/senate"),
    "rob-stafsholt": ("Sen.Stafsholt@legis.wisconsin.gov", "https://docs.legis.wisconsin.gov/2025/legislators/senate"),
    "mary-felzkowski": ("Sen.Felzkowski@legis.wisconsin.gov", "https://docs.legis.wisconsin.gov/2025/legislators/senate"),
    "john-jagler": ("Sen.Jagler@legis.wisconsin.gov", "https://docs.legis.wisconsin.gov/2025/legislators/senate"),
    "sarah-keyeski": ("Sen.Keyeski@legis.wisconsin.gov", "https://docs.legis.wisconsin.gov/2025/legislators/senate"),
    "howard-marklein": ("Sen.Marklein@legis.wi.gov", "https://docs.legis.wisconsin.gov/2025/legislators/senate"),
    "kristin-dassler-alfheim": ("Sen.Dassler-Alfheim@legis.wisconsin.gov", "https://docs.legis.wisconsin.gov/2025/legislators/senate"),
    "dan-feyen": ("Sen.Feyen@legis.wi.gov", "https://docs.legis.wisconsin.gov/2025/legislators/senate"),
    "jesse-james": ("Sen.James@legis.wisconsin.gov", "https://docs.legis.wisconsin.gov/2025/legislators/senate"),
    "patrick-testin": ("Sen.Testin@legis.wisconsin.gov", "https://docs.legis.wisconsin.gov/2025/legislators/senate"),
    "kelda-roys": ("Sen.Roys@legis.wisconsin.gov", "https://docs.legis.wisconsin.gov/2025/legislators/senate"),
    "aisha-gomez": ("rep.aisha.gomez@house.mn.gov", "https://www.house.mn.gov/members/profile/15531"),
    "anquam-mahamoud": ("rep.anquam.mahamoud@house.mn.gov", "https://www.house.mn.gov/members/profile/15639"),
    "samara-heavrin": ("Samara.Heavrin@kylegislature.gov", "https://legislature.ky.gov/Legislators/Pages/Legislator-Profile.aspx?DistrictNumber=18"),
    "valorie-taylor": ("valorie.taylor@vtleg.gov", "https://legislature.vermont.gov/people/single/2026/41956"),
}

# Round 2 (found by the new test-scorecard-invariants.py check, same scan re-run against
# the state-legislature office-label filter but WITHOUT the strict legis-domain allowlist
# used for round 1): multi-member districts (NH) and a cross-chamber NV collision the
# round-1 detector missed because it only looked at recognized party-caucus domains.
REPLACE_ROUND2 = {
    "rochelle-nguyen": ("Rochelle.Nguyen@sen.state.nv.us", "https://www.leg.state.nv.us/App/Legislator/A/Senate/Current/3"),
    "julie-pazina": ("Julie.Pazina@sen.state.nv.us", "https://www.leg.state.nv.us/App/Legislator/A/Senate/Current/12"),
    "lisa-krasner": ("Lisa.Krasner@sen.state.nv.us", "https://www.leg.state.nv.us/App/Legislator/A/Senate/Current/16"),
    "marc-tremblay-nh-coös-05": ("marc.tremblay@gc.nh.gov", "https://gc.nh.gov/downloads/Members.txt"),
    "william-boyd-iii-nh-hillsborough-12": ("Bill.Boyd@gc.nh.gov", "https://gc.nh.gov/downloads/Members.txt"),
    "gary-daniels-nh-hillsborough-43": ("Gary.Daniels@gc.nh.gov", "https://gc.nh.gov/downloads/Members.txt"),
    "katherine-prudhomme-o-brien-nh-rockingham-13": ("kpo@gc.nh.gov", "https://gc.nh.gov/downloads/Members.txt"),
    "jay-markel-nh-rockingham-18": ("Jay.Markell@gc.nh.gov", "https://gc.nh.gov/downloads/Members.txt"),
    "matt-sabourin-nh-rockingham-30": ("Matt.Sabourin@gc.nh.gov", "https://gc.nh.gov/downloads/Members.txt"),
}
BLANK_ROUND2 = {
    "billie-butler-nh-strafford-12": "NH's official member roster (gc.nh.gov/downloads/Members.txt) lists no email for this seat; the value on file was John Stone's (same Strafford 12 multi-member district).",
    "jeff-gonzalez": "No public personal email on assembly.ca.gov (Contact is a web form only); the templated-looking address on file (assemblymember.gonzalez@) is identical to Mark Gonzalez's record (AD54), a different person.",
    "mark-gonzalez": "No public personal email on assembly.ca.gov (Contact is a web form only); the templated-looking address on file (assemblymember.gonzalez@) is identical to Jeff Gonzalez's record (AD36), a different person.",
}

BLANK_NO_PUBLIC_EMAIL = "no public email on the official's government page (contact-form only); previous value belonged to a different official"
BLANK_SEAT_CHANGED = "officeholder no longer holds the seat used to look up a current address; previous value belonged to a different official"

BLANK_SPECIAL = {
    "nicole-cannizzaro": BLANK_SEAT_CHANGED + " (resigned 2026-11-20; NV Senate district 6 is vacant per leg.state.nv.us)",
    "jeff-stone": BLANK_SEAT_CHANGED + " (NV Senate district 20 is now held by Danielle Gallant per leg.state.nv.us)",
}


def main():
    wrong = json.load(open("/tmp/wrong_emails_strict.json"))
    records = {}
    n_replace = n_blank = 0
    for w in wrong:
        slug = w["slug"]
        key = f"{slug}@{w['state']}"
        if slug in REPLACE:
            email, src = REPLACE[slug]
            records[key] = {
                "profile": {
                    "email": email,
                    "confidence_note": (f"Email corrected {TODAY}: prior value belonged to "
                                         f"{w['matched_other']} (data-drift from enrich-from-openstates.py's "
                                         f"non-chamber-aware district match). Verified live on the official's "
                                         f"own government page: {src}"),
                },
                "sources_add": [src],
                "notes_append": f"[MBP-1202-EMAILS] email corrected {TODAY}, verified {src}",
            }
            n_replace += 1
        else:
            reason = BLANK_SPECIAL.get(slug, BLANK_NO_PUBLIC_EMAIL)
            records[key] = {
                "profile": {
                    "email": None,
                    "confidence_note": f"Email removed {TODAY}: {reason}. Prior value belonged to {w['matched_other']}.",
                },
                "notes_append": f"[MBP-1202-EMAILS] wrong email removed {TODAY} ({reason})",
            }
            n_blank += 1

    # Round 2: additional collisions the new test-scorecard-invariants.py check caught
    # (NV cross-chamber + NH multi-member-district pairs + CA templated duplicate) that
    # round 1's strict-domain-allowlist detector missed.
    STATE_BY_SLUG = {
        "rochelle-nguyen": "NV", "julie-pazina": "NV", "lisa-krasner": "NV",
        "marc-tremblay-nh-coös-05": "NH", "william-boyd-iii-nh-hillsborough-12": "NH",
        "gary-daniels-nh-hillsborough-43": "NH",
        "katherine-prudhomme-o-brien-nh-rockingham-13": "NH",
        "jay-markel-nh-rockingham-18": "NH", "matt-sabourin-nh-rockingham-30": "NH",
        "billie-butler-nh-strafford-12": "NH", "jeff-gonzalez": "CA", "mark-gonzalez": "CA",
    }
    for slug, (email, src) in REPLACE_ROUND2.items():
        key = f"{slug}@{STATE_BY_SLUG[slug]}"
        records[key] = {
            "profile": {
                "email": email,
                "confidence_note": (f"Email corrected {TODAY}: prior value was another official's "
                                     f"address (multi-member-district / cross-chamber collision). "
                                     f"Verified live on the official's own government page: {src}"),
            },
            "sources_add": [src],
            "notes_append": f"[MBP-1202-EMAILS] email corrected {TODAY} (round 2), verified {src}",
        }
        n_replace += 1
    for slug, reason in BLANK_ROUND2.items():
        key = f"{slug}@{STATE_BY_SLUG[slug]}"
        records[key] = {
            "profile": {
                "email": None,
                "confidence_note": f"Email removed {TODAY}: {reason}",
            },
            "notes_append": f"[MBP-1202-EMAILS] wrong email removed {TODAY} (round 2): {reason}",
        }
        n_blank += 1

    dossier = {
        "_meta": {"author": "max", "date": TODAY,
                   "note": "MBP-1202-EMAILS: fix provably-wrong official emails (193-count audit recount)"},
        "reset_unspecified": False,
        "records": records,
    }
    json.dump(dossier, open("refinements/mbp-1202-wrong-official-emails.json", "w"), indent=1)
    print(f"records: {len(records)}  replace: {n_replace}  blank: {n_blank}")


if __name__ == "__main__":
    main()
