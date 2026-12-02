#!/usr/bin/env python3
"""fix-wrong-official-contact-mbp1202b.py — MBP-1202-EMAILS follow-up.

Fixes phone/website/office/district_office left wrong by the same
enrich-from-openstates.py bug (chamber-blind district match) that corrupted
emails, fixed separately in refinements/mbp-1202-wrong-official-emails.json.

Scope, per Adam's follow-up order:
  - phone, website, profile.office, profile.district_office on state
    legislators only.
  - Never profile.email (already fixed) or profile.campaign_website
    (MBP-1202-CITSEL owns that field).
  - Replace only with a value read today on the official's OWN government
    page (source kept in sources_add + confidence_note); blank when proven
    wrong and no right value found; leave everything else (legitimate
    shared-office/phone patterns, or genuinely can't-tell) untouched.
"""
import json

TODAY = "2026-12-02"
SRC = {}  # slug -> extra note on source if not already obvious


def rec(email_note_person, source_urls, **fields):
    """Build one dossier entry. 'website' is a TOP-LEVEL candidate field, applied
    by refine-records.py only via the entry's "set" block (rec[k] = v) — never
    via "profile". Every other field here (phone/office/district_office) lives
    under candidate.profile, applied via the entry's "profile" block."""
    prof = {k: v for k, v in fields.items() if k != "website"}
    out = {}
    if "website" in fields:
        out["set"] = {"website": fields["website"]}
    prof["confidence_note"] = (
        f"Contact fields corrected {TODAY} (MBP-1202-EMAILS follow-up): "
        f"prior value(s) belonged to {email_note_person} (same enrich-from-openstates.py "
        f"chamber-blind match that corrupted the email, fixed separately). "
        f"Verified live on the official's own government page: {', '.join(source_urls)}"
    )
    out["profile"] = prof
    out["sources_add"] = source_urls
    out["notes_append"] = f"[MBP-1202-EMAILS-B] phone/website/office corrected {TODAY}, verified {', '.join(source_urls)}"
    return out


def blank(reason, **fields):
    prof = {k: None for k in fields if k != "website"}
    out = {}
    if "website" in fields:
        out["set"] = {"website": None}
    prof["confidence_note"] = f"Contact fields removed {TODAY} (MBP-1202-EMAILS follow-up): {reason}"
    out["profile"] = prof
    out["notes_append"] = f"[MBP-1202-EMAILS-B] wrong phone/website/office removed {TODAY}: {reason}"
    return out


def main():
    records = {}

    # ---------------- PA House (123 replace) ----------------
    pa = json.load(open("/tmp/pa_final_fix.json"))
    for p in pa:
        key = f"{p['slug']}@PA"
        # Keep phone in the site's existing dash format, e.g. 717-705-2004.
        digits = p["phone"].replace("(", "").replace(") ", "-").replace(")", "")
        records[key] = rec("another PA House member (cascading internal-id shift)", [p["url"]],
                            phone=digits, office=p["office"], district_office=p["district_office"],
                            website=p["url"])

    # ---------------- NV Senate ----------------
    nv_contact = json.load(open("/tmp/nv_senate_contact.json"))
    nv_slug_seat = {
        "michelee-crawford": 1, "edgar-flores": 2, "rochelle-nguyen": 3, "dina-neal": 4,
        "carrie-buck": 5, "roberta-lange": 7, "marilyn-dondero-loop": 8, "melanie-scheible": 9,
        "fabian-donate": 10, "lori-rogich": 11, "julie-pazina": 12, "skip-daly": 13,
        "ira-hansen": 14, "angie-taylor": 15, "lisa-krasner": 16, "robin-titus": 17,
        "john-steinbeck": 18, "john-ellison": 19, "james-ohrenschall": 21,
    }
    for slug, seat in nv_slug_seat.items():
        c = nv_contact[str(seat)]
        url = f"https://www.leg.state.nv.us/App/Legislator/A/Senate/Current/{seat}"
        office = f"Room {c['cc_room']}, Nevada Senate 401 S. Carson St., Carson City, NV 89701"
        district_office = f"Room {c['lv_room']}, Grant Sawyer State Office Building 555 E. Washington Ave., Las Vegas, NV 89101"
        phone = c["phone"].replace("(", "").replace(") ", "-")
        key = f"{slug}@NV"
        records[key] = rec("the Assembly member sharing the same district number", [url],
                            phone=phone, office=office, district_office=district_office, website=url)

    for slug, reason in {
        "nicole-cannizzaro": "resigned 2026-11-20; NV Senate district 6 is vacant, no current officeholder page to verify against",
        "jeff-stone": "NV Senate district 20 is now held by Danielle Gallant; Stone's own current contact info is not published",
    }.items():
        key = f"{slug}@NV"
        records[key] = blank(reason, phone=None, office=None, district_office=None, website=None)

    # ---------------- WI Senate ----------------
    wi_contact = json.load(open("/tmp/wi_senate_contact.json"))
    for slug, c in wi_contact.items():
        key = f"{slug}@WI"
        phone = c["phone"].replace("(", "").replace(") ", "-")
        records[key] = rec("the Assembly member sharing the same district number", [c["website"]],
                            phone=phone, office=c["office"], website=c["website"])

    # ---------------- NH House (website only; phone/office are the legit
    # chamber-wide switchboard + mailing address, confirmed by sample) ----
    nh_pid = {
        "marc-tremblay-nh-coös-05": 6469,
        "william-boyd-iii-nh-hillsborough-12": 10347,
        "gary-daniels-nh-hillsborough-43": 423,
        "katherine-prudhomme-o-brien-nh-rockingham-13": 903,
        "jay-markel-nh-rockingham-18": 11413,
        "matt-sabourin-nh-rockingham-30": 11420,
        "billie-butler-nh-strafford-12": 11524,
    }
    for slug, pid in nh_pid.items():
        url = f"https://gc.nh.gov/house/members/member.aspx?pid={pid}"
        key = f"{slug}@NH"
        records[key] = rec("another member of the same multi-member district", [url], website=url)

    # ---------------- MN House (phone swap + one placeholder office) ----
    records["aisha-gomez@MN"] = rec("Anquam Mahamoud (mutual phone swap)",
                                     ["https://www.house.mn.gov/members/profile/15531"],
                                     phone="651-296-7152")
    records["anquam-mahamoud@MN"] = rec("Aisha Gomez (mutual phone swap)",
                                         ["https://www.house.mn.gov/members/profile/15639"],
                                         phone="651-296-0294",
                                         office="Centennial Office Building 658 Cedar St., 5th Floor, St. Paul, MN 55155")

    # ---------------- CA Assembly (website only, except Ramos's office
    # placeholder; phone/district_office already correct, verified) ------
    records["steve-bennett@CA"] = rec("the templated a37.asmdc.org duplicate (shared with Gregg Hart, AD37)",
                                       ["https://bennett.asmdc.org/contact"], website="https://bennett.asmdc.org/")
    records["james-ramos@CA"] = rec("the templated a40.asmdc.org duplicate (shared with Pilar Schiavo, AD40)",
                                     ["https://ramos.asmdc.org/contact"], website="https://ramos.asmdc.org/",
                                     office="State Capitol, P.O. Box 942849, Sacramento, CA 94249-0045")
    records["mike-gipson@CA"] = rec("the templated a64.asmdc.org duplicate (shared with Blanca Pacheco, AD64)",
                                     ["https://gipson.asmdc.org/contact"], website="https://gipson.asmdc.org/")

    # ---------------- PA: Rich Irvin (separate find, same website symptom; his
    # phone/office/district_office are also wrong vs his own bio page) --------
    records["rich-irvin@PA"] = rec("Andrea C. Verobish (his record pointed at her bio id)",
                                    ["https://www.palegis.us/house/members/bio/1691/rep-irvin"],
                                    phone="717-787-3335",
                                    office="209 Ryan Office Building, P.O. Box 202081, Harrisburg, PA 17120-2081",
                                    district_office="612 Pennsylvania Avenue, Huntingdon, PA 16652",
                                    website="https://www.palegis.us/house/members/bio/1691/rep-irvin")

    # ---------------- RI House: 44 representatives whose website field was
    # literally Lauren H. Carson's page (a pre-existing, separately-caused bug
    # named in the 2026-11-22 site audit, finding #2 -- not enrich-from-openstates,
    # but the same class of "wrong official's info reaches a constituent" harm,
    # and caught live by the new website-identity invariant). Each URL below was
    # fetched today and confirmed to render that representative's own name/district
    # before being accepted; Carson's own record is untouched (already correct). ----
    ri_fix = json.load(open("/tmp/ri_website_fix.json"))
    for slug, url in ri_fix.items():
        key = f"{slug}@RI"
        records[key] = rec("Lauren H. Carson (pre-existing, site-wide stale website bug, not enrich-from-openstates)",
                            [url], website=url)

    dossier = {
        "_meta": {"author": "max", "date": TODAY,
                   "note": "MBP-1202-EMAILS follow-up: fix phone/website/office left wrong by the same chamber-blind match bug, plus RI's separately-caused 44-way stale website"},
        "reset_unspecified": False,
        "records": records,
    }
    json.dump(dossier, open("refinements/mbp-1202-wrong-official-contact.json", "w"), indent=1)
    print(f"records: {len(records)}")


if __name__ == "__main__":
    main()
