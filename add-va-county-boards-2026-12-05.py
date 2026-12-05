#!/usr/bin/env python3
"""
add-va-county-boards-2026-12-05.py — sitting county-board/supervisor members for
Virginia's six largest counties that previously had only a sheriff (and in some
cases a Commonwealth's Attorney) on file: Fairfax, Prince William, Loudoun,
Henrico, Chesterfield, Arlington.

CID SRC-1205-VA-BOARDS. Roster-only scaffolds, ungraded (scores null/N/A mask
matches the standing local-record template used by add-va-sheriffs-roster and
the Fredericksburg/Justin-Carter addition). Verified 2026-12-05 against each
county's own official Board of Supervisors / County Board website (bio pages,
district pages, or the official "Board Members & Districts" flyer where a
county had no individual bio photo). Party is the VPAP committee "Party:"
label where VPAP resolved cleanly; "Unknown" where VPAP returned no record or
was rate-limited (never guessed).

Jurisdiction spelling: base "County Name County" (no ", Virginia" suffix),
matching the convention used by every existing sheriff record in these six
counties and by the Stafford/Spotsylvania supervisor records. (Three existing
Commonwealth's Attorney records -- Fairfax, Loudoun, Arlington -- use the
", Virginia" variant; that is a pre-existing inconsistency, not something this
pass changes.)

Idempotent: re-running with --apply after a prior successful run is a no-op
(slug+state already present -> skipped). Use --dry-run first.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).parent
SCORECARD = BASE / "data" / "scorecard.json"
TODAY = "2026-12-05"
CID = "SRC-1205-VA-BOARDS"

LOCAL_SCORES = {
    "sanctity_of_life": [None, None, "N/A", "N/A", "N/A"],
    "biblical_marriage": [None, "N/A", None, "N/A", None],
    "family_child_sovereignty": [None, None, None, "N/A", "N/A"],
    "christian_liberty": [None, "N/A", None, None, None],
    "economic_stewardship": ["N/A", "N/A", None, "N/A", "N/A"],
    "election_integrity": [None, None, "N/A", "N/A", None],
    "border_immigration": ["N/A", None, None, "N/A", "N/A"],
    "self_defense": [None, None, "N/A", "N/A", "N/A"],
    "foreign_policy_restraint": ["N/A", "N/A", "N/A", "N/A", "N/A"],
    "industry_capture": ["N/A", "N/A", "N/A", "N/A", "N/A"],
    "public_justice": [None, None, None, None, None],
    "refuse_federal_overreach": ["N/A", "N/A", "N/A", "N/A", "N/A"],
    "refuse_state_overreach": [None, None, None, None, None],
}


def rec(name, slug, office, jurisdiction, party, photo, website, sources,
        background, education=None, religion=None, prev_opp=None,
        next_year=None, next_date=None, next_type=None, extra_note=""):
    note = (f"Added {CID} ({TODAY}). Sitting member verified against the "
            f"county's own official Board of Supervisors / County Board "
            f"website, current as of {TODAY}. Ungraded roster scaffold -- "
            f"not scored.")
    if extra_note:
        note += " " + extra_note
    return {
        "name": name,
        "slug": slug,
        "office": office,
        "jurisdiction": jurisdiction,
        "level": "local",
        "party": party,
        "district": None,
        "state": "VA",
        "status": "active",
        "scores": {k: list(v) for k, v in LOCAL_SCORES.items()},
        "notes": note,
        "photo": photo,
        "website": website,
        "sources": sources,
        "profile": {
            "religion": religion,
            "net_worth": None,
            "birthplace": None,
            "education": education,
            "background": background,
            "prev_election_opponent": prev_opp,
            "next_election_year": next_year,
            "next_election_contenders": [],
            "confidence": None,
            "confidence_note": (f"{TODAY} -- ADDED as roster scaffold: verified "
                                 f"against the county's official website. Unscored. {CID}."),
            "last_refined": TODAY,
            "next_election_date": next_date,
            "next_election_type": next_type,
        },
        "footnotes": {},
        "answer_footnotes": {},
        "claims": [],
    }


NEW = []

# ---------------------------------------------------------------------------
# ARLINGTON COUNTY BOARD (5 members, at-large, no districts)
# ---------------------------------------------------------------------------
AR_SRC = ["https://www.arlingtonva.us/Government/Departments/County-Board/County-Board-Members"]

NEW.append(rec(
    "Matt de Ferranti", "matt-de-ferranti",
    "County Board — At-Large (Chair)", "Arlington County", "D",
    None, "https://www.arlingtonva.us/Government/Departments/County-Board/County-Board-Members/Matt-de-Ferranti",
    AR_SRC + ["https://www.arlingtonva.us/Government/Departments/County-Board/County-Board-Members/Matt-de-Ferranti",
              "https://www.vpap.org/candidates/262634-matt-de-ferranti/"],
    "First elected to the Arlington County Board in November 2018; unanimously "
    "elected Chair by his colleagues Jan. 4, 2021 and again Jan. 5, 2026. Elected "
    "Chair of the Northern Virginia Transportation Commission (Jan. 2024) and "
    "Chair of the Northern Virginia Regional Commission (2025); appointed to the "
    "WMATA Board (July 2025). Career: teacher in a low-income Houston community, "
    "then attorney (land use/economic development for local governments); advocate "
    "for Feeding America, Habitat for Humanity, Rebuilding Together, the Education "
    "Trust, and the National Indian Education Association. Lives in Rock Spring "
    "with his wife Brooke and their children.",
    education="2015 graduate, Leadership Arlington; 2016 graduate, Sorensen Institute for Political "
              "Leadership (UVA); 2017 graduate, Arlington Neighborhood College. Grew up in McLean, VA.",
    next_year=2026, next_date="2026-11-03", next_type="general",
    extra_note="Ran for reelection on the Nov. 3, 2026 general ballot (nonpartisan on the ballot "
               "per VA law for this office, though VPAP lists his committee as Democrat) against "
               "Audrey Clement (I) and David Sisson (I); the county's own site still listed him as "
               "sitting Chair as of this pass (Dec. 5, 2026), which this record treats as authoritative "
               "-- the Nov. 3 race outcome was not separately confirmed.",
))

NEW.append(rec(
    "Maureen Coffey", "maureen-coffey",
    "County Board — At-Large (Vice-Chair)", "Arlington County", "D",
    None, "https://www.arlingtonva.us/Government/Departments/County-Board/County-Board-Members/Maureen-Coffey",
    AR_SRC + ["https://www.arlingtonva.us/Government/Departments/County-Board/County-Board-Members/Maureen-Coffey",
              "https://www.vpap.org/candidates/449683-maureen-e-coffey/"],
    "Began her first term in January 2024 -- the youngest person ever elected to "
    "the Arlington County Board; unanimously elected Vice Chair Jan. 5, 2026. "
    "Policy focus: housing/renters' rights, child care, transportation, community "
    "engagement. Co-leads the Board's Audit Committee; liaison to the Commission "
    "on the Status of Women, Community Development Citizens Advisory Committee, "
    "Housing Commission, Transportation Commission, and Tenant-Landlord Commission; "
    "Board's Legislative Affairs Liaison; serves on the Northern Virginia "
    "Transportation Commission. Previously worked on the Early Childhood Policy "
    "team at the Center for American Progress and at the Institute for Women's "
    "Policy Research.",
    education="B.A. Economics, Oberlin College; Master of Public Policy, University of Virginia.",
    next_year=2027, next_date="2027-11-02", next_type="general",
))

NEW.append(rec(
    "Susan Cunningham", "susan-cunningham",
    "County Board — At-Large", "Arlington County", "D",
    None, "https://www.arlingtonva.us/Government/Departments/County-Board/County-Board-Members/Susan-Cunningham",
    AR_SRC + ["https://www.arlingtonva.us/Government/Departments/County-Board/County-Board-Members/Susan-Cunningham",
              "https://www.vpap.org/candidates/449683-maureen-e-coffey/"],
    "In office since 2024; champion for climate resilience, affordable housing, "
    "fiscal balance, government transparency, and community connection. Co-leads "
    "the Board's Audit Committee; liaison to National Landing BID, Community "
    "Oversight Board, Community Services Board, C2E2 (Climate Change, Energy and "
    "Environment), Fiscal Affairs, Forestry and Natural Resources, and Park & "
    "Recreation/Sports Commissions. Represents Arlington on transportation and "
    "climate at the Metropolitan Washington Council of Governments. CEO of C2 "
    "Change Solutions; prior interim-executive roles at AHC (Affordable Homes & "
    "Communities), Arlington Thrive, and Venture Philanthropy Partners; executive "
    "roles at the U.S. Treasury Department and McKinsey & Company.",
    next_year=2027, next_date="2027-11-02", next_type="general",
    extra_note="Party confirmed via the same VPAP race page as Coffey (both are up together in the "
               "Nov. 2027 Arlington County Board at-large race).",
))

NEW.append(rec(
    "Julius D. \"JD\" Spain, Sr.", "jd-spain-sr",
    "County Board — At-Large", "Arlington County", "D",
    None, "https://www.arlingtonva.us/Government/Departments/County-Board/County-Board-Members/Julius-D.-JD-Spain-Sr",
    AR_SRC + ["https://www.arlingtonva.us/Government/Departments/County-Board/County-Board-Members/Julius-D.-JD-Spain-Sr",
              "https://www.vpap.org/donors/449436-spain-for-arlington-county-board-jd/"],
    "Elected to the Arlington County Board in November 2024 -- the first general "
    "election in Arlington conducted using ranked-choice voting. Retired U.S. "
    "Marine Corps Master Gunnery Sergeant (26 years), combat veteran (first wave, "
    "Task Force Tarawa, 2003 OIF-1 invasion of Iraq); four-year diplomatic "
    "assignment in Brussels supporting the U.S. Ambassador to NATO, the Secretary "
    "of State, and the President; Senate congressional fellow (2011); Marine Corps "
    "Office of Legislative Affairs; federal investigator, DoD Office of Inspector "
    "General; awarded the Legion of Merit. Senior business leader at a Tysons "
    "Corner management-consulting firm. Appointed to Arlington's Civil Service "
    "Commission (2015); elected President of the NAACP Arlington Branch (2018, "
    "two terms); later Regional Vice President for Virginia, NAACP (13 Northern "
    "Virginia branches).",
    next_year=2028, next_date="2028-11-07", next_type="general",
    extra_note="Party confirmed via his committee's VPAP donor page, which lists its Industry as "
               "'Democrat - Leadership/Candidate Committee.'",
))

NEW.append(rec(
    "Takis P. Karantonis", "takis-p-karantonis",
    "County Board — At-Large", "Arlington County", "D",
    None, "https://www.arlingtonva.us/Government/Departments/County-Board/County-Board-Members/Takis-P-Karantonis",
    AR_SRC + ["https://www.arlingtonva.us/Government/Departments/County-Board/County-Board-Members/Takis-P-Karantonis",
              "https://www.vpap.org/candidates/364248-takis-karantonis/"],
    "Economist and urban planner (25+ years). First elected in a 2020 special "
    "election; re-elected 2021 and Nov. 4, 2025 (64.65% of the vote). Served as "
    "Vice Chair in 2024 and Chair in 2025. Represents Arlington on the "
    "Metropolitan Washington Council of Governments board; former chair of COG's "
    "Region Forward Coalition and its Climate, Energy and Environment Policy and "
    "Air Quality Committees. Born in Athens, Greece; master's in urban and "
    "regional economics from Berlin's Freie Universität. Senior Advisor, Small "
    "Business Micro-Loan Program, Enterprise Development Group of the Ethiopian "
    "Community Development Center; Executive Director, Columbia Pike "
    "Revitalization Organization (2009-2016). An Arlingtonian for 22 years; "
    "graduate of Leadership Arlington (2010) and the UVA Sorensen Institute for "
    "Political Leadership (2017).",
    next_year=2029, next_date="2029-11-06", next_type="general",
))

# ---------------------------------------------------------------------------
# HENRICO COUNTY BOARD OF SUPERVISORS (5 members, magisterial districts)
# ---------------------------------------------------------------------------
HC_BASE = "https://henrico.gov/supervisors/"

NEW.append(rec(
    "Daniel J. Schmitt", "daniel-j-schmitt",
    "Board of Supervisors — Brookland District", "Henrico County", "R",
    "assets/photos/va/daniel-j-schmitt.jpg",
    "https://henrico.gov/supervisors/brookland-district/",
    [HC_BASE, "https://henrico.gov/supervisors/brookland-district/",
     "https://www.vpap.org/donors/322808-schmitt-for-henrico-county-board-of-supervisors-dan/"],
    "First elected to represent the Brookland Magisterial District in November "
    "2018; reelected twice; currently serving his second full term. Board Chair "
    "in 2021 and 2025. Founder/president of event-staffing company RMC Events; "
    "serves on the boards of Richmond Region Tourism, Sportable, and the Greater "
    "Richmond Transit Company; longtime board member (incl. president), Glen "
    "Allen Youth Athletic Association.",
    education="B.S., Business Administration, University of Richmond.",
))

NEW.append(rec(
    "Roscoe D. Cooper III", "roscoe-d-cooper-iii",
    "Board of Supervisors — Fairfield District (Chair)", "Henrico County", "D",
    "assets/photos/va/roscoe-d-cooper-iii.jpg",
    "https://henrico.gov/supervisors/fairfield-district/",
    [HC_BASE, "https://henrico.gov/supervisors/fairfield-district/",
     "https://www.vpap.org/donors/456379-cooper-for-henrico-county-supervisor-roscoe/"],
    "Serving his first term as Fairfield District supervisor, elected November "
    "2023; current Board Chair. Previously elected twice to the Henrico County "
    "School Board as Fairfield's representative (2016-2023). Pastor, Rising Mount "
    "Zion Baptist Church; former president, Baptist Ministers Conference of "
    "Richmond & Vicinity; chair, board of directors, Capital Area Health Network; "
    "member, Religious Advisory Committee for Sen. Mark Warner.",
    education="Graduate of Henrico High School; B.A., Virginia Union University; Master of Divinity, "
              "Samuel DeWitt Proctor School of Theology at Virginia Union; Doctor of Divinity, Richmond "
              "Virginia Seminary.",
    religion="Baptist (ordained pastor, Rising Mount Zion Baptist Church) -- stated directly on his "
             "official county bio, not inferred.",
))

NEW.append(rec(
    "Misty D. Roundtree", "misty-d-roundtree",
    "Board of Supervisors — Three Chopt District (Vice Chair)", "Henrico County", "Unknown",
    "assets/photos/va/misty-d-roundtree.jpg",
    "https://henrico.gov/supervisors/three-chopt-district/",
    [HC_BASE, "https://henrico.gov/supervisors/three-chopt-district/"],
    "Serving her first term as Three Chopt District supervisor, elected November "
    "2023; current Board Vice Chair. Serves on the Capital Region Airport "
    "Commission, PlanRVA Commission, Board of Social Services, Local Emergency "
    "Planning Committee, and Parks and Recreation Advisory Commission. Founding "
    "attorney, JustLaw, PLLC; guardian ad litem for children and incapacitated "
    "adults; court-appointed counsel for indigent defendants in Henrico. 2023 "
    "recipient, Virginia Lawyers Weekly's Influential Women in the Law award; "
    "2024 recipient, Women Who Drive Richmond award. U.S. Army veteran.",
    education="B.A., Virginia Commonwealth University; J.D., Marshall Wythe School of Law, College of "
              "William and Mary.",
    extra_note="VPAP has no candidate-committee record for her under either 'Roundtree' or the "
               "misspelling 'Rountree' as of this pass -- marked Unknown rather than guessed.",
))

NEW.append(rec(
    "Jody K. Rogish", "jody-k-rogish",
    "Board of Supervisors — Tuckahoe District", "Henrico County", "D",
    "assets/photos/va/jody-k-rogish.jpg",
    "https://henrico.gov/supervisors/tuckahoe-district/",
    [HC_BASE, "https://henrico.gov/supervisors/tuckahoe-district/",
     "https://www.vpap.org/donors/454624-rogish-for-henrico-county-supervisor-jody/"],
    "First elected to the Board of Supervisors in November 2023; serving his "
    "initial term as Tuckahoe District supervisor. Previously a consultant with "
    "technology firm !mpactmakers, serving as an IT project manager for the "
    "Virginia Department of Corrections. Coaches baseball and softball for "
    "Tuckahoe Little League; serves on its board of directors as VP for baseball.",
    education="Bachelor's degree and Master of Science in Public Policy and Management, Carnegie Mellon "
              "University.",
))

NEW.append(rec(
    "Tyrone E. Nelson", "tyrone-e-nelson",
    "Board of Supervisors — Varina District", "Henrico County", "D",
    "assets/photos/va/tyrone-e-nelson.jpg",
    "https://henrico.gov/supervisors/varina-district/",
    [HC_BASE, "https://henrico.gov/supervisors/varina-district/",
     "https://www.vpap.org/donors/205571-nelson-for-henrico-county-supervisor-tyrone/"],
    "First elected to represent the Varina Magisterial District in 2011; "
    "re-elected every cycle since. Serves on the Virginia Parole Board, Greater "
    "Richmond Transit Company board, Capital Region Airport Commission, Central "
    "Virginia Transit Authority, and Richmond Region Planning District "
    "Commission. Pastor, Sixth Mount Zion Baptist Church, Richmond.",
    education="Master of Divinity, Virginia Union University-Samuel DeWitt Proctor School of Theology; "
              "B.S. Business Administration, Virginia Commonwealth University; Associate Degree in "
              "Business, J. Sargeant Reynolds Community College.",
    religion="Baptist (pastor, Sixth Mount Zion Baptist Church) -- stated directly on his official "
             "county bio.",
))

# ---------------------------------------------------------------------------
# CHESTERFIELD COUNTY BOARD OF SUPERVISORS (5 members)
# ---------------------------------------------------------------------------
CF_BASE = "https://www.chesterfield.gov/1218/Board-of-Supervisors"

NEW.append(rec(
    "Mark S. Miller", "mark-s-miller",
    "Board of Supervisors — Midlothian District (Chair)", "Chesterfield County", "Unknown",
    "assets/photos/va/mark-s-miller.jpg",
    "https://www.chesterfield.gov/1240/Midlothian-District---Miller",
    [CF_BASE, "https://www.chesterfield.gov/1240/Midlothian-District---Miller"],
    "Elected Midlothian District Supervisor in a November 2022 special election "
    "(oath of office Nov. 16, 2022); re-elected November 2023, first full 4-year "
    "term began Jan. 1, 2024 (current term 2024-2027). Elected the Board's Vice "
    "Chair in 2024 and 2025, and Chair in 2026. Professional counselor at "
    "Brightpoint Community College (12 years); previously Chesterfield Mental "
    "Health Support Services (13 years; named 'Employee of the Year' 2007) and a "
    "drug-treatment counselor at Chippenham Hospital's Tucker Pavilion. Licensed "
    "Professional Counselor (LPC) and Certified Substance Abuse Counselor (CSAC) "
    "in Virginia.",
    education="B.A., Secondary Education in English, University of Pittsburgh; M.S., Psychology, "
              "Shippensburg University; Ph.D., Clinical Psychology, California Institute of Integral "
              "Studies.",
    extra_note="VPAP has no candidate-committee record under 'Mark Miller' / 'Mark S. Miller' tied to "
               "Chesterfield as of this pass -- marked Unknown rather than guessed.",
))

NEW.append(rec(
    "Kevin Carroll", "kevin-carroll",
    "Board of Supervisors — Matoaca District (Vice Chair)", "Chesterfield County", "Unknown",
    "assets/photos/va/kevin-carroll.jpg",
    "https://www.chesterfield.gov/1242/Matoaca-District---Carroll",
    [CF_BASE, "https://www.chesterfield.gov/1242/Matoaca-District---Carroll"],
    "Re-elected Matoaca District Supervisor in November 2023; began his second "
    "4-year term Jan. 1, 2024 (current term 2024-2027). Elected the Board's Vice "
    "Chair in 2020 and 2026, and Chair in 2023. 32-year Chesterfield County "
    "police officer (Uniform Operations, Anti-Crime Task Force, one of the first "
    "detectives in the newly formed Major Case Section, promoted to Sergeant "
    "1999); president of both the Virginia and Chesterfield Fraternal Orders of "
    "Police; retired October 2018; continued part-time as a general instructor "
    "(firearms, interview/interrogation, constitutional law) for over 20 years.",
    extra_note="VPAP's own candidate-committee page for his 'Carroll for Chesterfield County "
               "Supervisor' committee returned a bot/human-verification wall on this pass rather than "
               "data -- not pursued per the no-captcha-solving rule; marked Unknown rather than guessed.",
))

NEW.append(rec(
    "Jim Ingle", "jim-ingle",
    "Board of Supervisors — Bermuda District", "Chesterfield County", "Unknown",
    "assets/photos/va/jim-ingle.jpg",
    "https://www.chesterfield.gov/1238/Bermuda-District---Ingle",
    [CF_BASE, "https://www.chesterfield.gov/1238/Bermuda-District---Ingle"],
    "Re-elected Bermuda District Supervisor in November 2023; began his second "
    "4-year term Jan. 1, 2024 (current term 2024-2027). Elected the Board's Vice "
    "Chair in 2023, and Chair in 2025. Local businessman; two decades as a "
    "missionary to young men at the Bon Air Juvenile Facility; Cub Scout "
    "Cubmaster and Boy Scout Troop Committee member; serves on the Chester YMCA "
    "board. Career spans sales, construction, and consulting before joining "
    "local small business RJ Smith Companies.",
    education="Associate's Degree in Business, Richard Bland College; Bachelor's degree in Economics, "
              "College of William and Mary.",
    religion="Member, Parkway Baptist Church (serves on its Pastoral Support team and Safety Committee, "
             "and co-leads a small group) -- stated directly on his official county bio.",
    extra_note="VPAP bot-walled on this pass for his name; not pursued per the no-captcha-solving rule "
               "-- marked Unknown rather than guessed.",
))

NEW.append(rec(
    "Jessica Schneider", "jessica-schneider-chesterfield",
    "Board of Supervisors — Clover Hill District", "Chesterfield County", "Unknown",
    "assets/photos/va/jessica-schneider-chesterfield.jpg",
    "https://www.chesterfield.gov/1246/Clover-Hill-District---Schneider",
    [CF_BASE, "https://www.chesterfield.gov/1246/Clover-Hill-District---Schneider"],
    "Elected Clover Hill District Supervisor in November 2023; took her oath of "
    "office Dec. 21, 2023 (current term 2024-2027). Served seven years on her "
    "HOA's architectural committee and board (incl. four years as president). "
    "Serves on the Manchester YMCA board. Career began in the restaurant "
    "industry before pursuing an interior-design degree; freelance staging and "
    "design for commercial and residential clients nationwide; also private "
    "catering and cheesemongering experience.",
    extra_note="VPAP bot-walled on this pass for her name; not pursued per the no-captcha-solving rule "
               "-- marked Unknown rather than guessed. Slug disambiguated from an unrelated existing "
               "'jessica-schneider' record elsewhere in the scorecard.",
))

NEW.append(rec(
    "LeQuan M. Hylton", "lequan-m-hylton",
    "Board of Supervisors — Dale District", "Chesterfield County", "Unknown",
    "assets/photos/va/lequan-m-hylton.jpg",
    "https://www.chesterfield.gov/1244/Dale-District---Hylton",
    [CF_BASE, "https://www.chesterfield.gov/1244/Dale-District---Hylton",
     "https://ballotpedia.org/Chesterfield_County,_Virginia,_elections,_2026"],
    "Appointed by the Board of Supervisors to fill the Dale District seat in an "
    "interim role following the death of five-term supervisor James M. 'Jim' "
    "Holland. Won the Nov. 3, 2026 special election unopposed on the general "
    "ballot (ran, and lost no contest, in the Aug. 4, 2026 Democratic primary "
    "against Kathryn Crosby per Ballotpedia; the Nov. 3 general listed only "
    "Hylton, nonpartisan per VA law for the office) to serve the remainder of Mr. "
    "Holland's term, which the county's site states runs through 2027. Born in "
    "Martinsville, VA; moved to Chesterfield in 1998. Realtor and licensed "
    "builder; Lieutenant Colonel, U.S. Army Reserve; combat veteran of "
    "Afghanistan (commanded logistics, engineering, construction, and "
    "acquisition units). Served on the Chesterfield County Planning Commission "
    "2019-2025; co-chaired the county's Housing Diversity (Affordable Housing) "
    "Working Group; chairs Ujima, a philanthropic giving circle.",
    education="B.S., Business Management (concentration in Human Resources), Virginia State University; "
              "M.B.A., Averett University; Ph.D., Public Policy and Administration, Virginia Commonwealth "
              "University; graduate, UVA Sorensen Institute for Political Leadership and the Harvard "
              "Business School Program for Leadership Development.",
    extra_note="The county's own bio page still shows 'Term: 2025-2026' (the interim-appointment "
               "window) and had not yet been updated to reflect his Nov. 3, 2026 special-election win "
               "as of this pass -- flagged here rather than silently corrected, since the page itself is "
               "the source. VPAP bot-walled for his name; not pursued per the no-captcha-solving rule.",
))

# ---------------------------------------------------------------------------
# PRINCE WILLIAM COUNTY BOARD OF COUNTY SUPERVISORS (8 members)
# ---------------------------------------------------------------------------
PW_BASE = "https://www.pwcva.gov/department/board-county-supervisors"

NEW.append(rec(
    "Deshundra Jefferson", "deshundra-jefferson",
    "Board of County Supervisors — Chair-At-Large", "Prince William County", "Unknown",
    "assets/photos/va/deshundra-jefferson.jpg",
    "https://www.pwcva.gov/department/board-county-supervisors/chair-large-deshundra-jefferson",
    [PW_BASE, "https://www.pwcva.gov/department/board-county-supervisors/chair-large-deshundra-jefferson"],
    "Assumed office Jan. 1, 2024 -- the first person of color to serve as Chair "
    "of the Prince William Board of County Supervisors. Former investigative "
    "reporter (CNN/Money, the Associated Press, New York Magazine, and other "
    "outlets); worked on Capitol Hill on voting rights, rural broadband access, "
    "and federal education funding. Serves on the Northern Virginia "
    "Transportation Authority and the Metropolitan Washington Council of "
    "Governments board. Single mother; moved to Prince William County after "
    "saving for her first home while living with her son in a one-bedroom "
    "apartment.",
    education="B.A., Political Science, cum laude, Columbia University; M.A., Communication, Johns "
              "Hopkins University. Graduate, Leadership Prince William and the VACo Virginia Certified "
              "County Supervisors' Program.",
    extra_note="VPAP bot-walled for her name on this pass; not pursued per the no-captcha-solving rule "
               "-- marked Unknown rather than guessed.",
))

NEW.append(rec(
    "Tom Gordy", "tom-gordy",
    "Board of County Supervisors — Brentsville District (Chair Pro-Tem)", "Prince William County", "Unknown",
    "assets/photos/va/tom-gordy.jpg",
    "https://www.pwcva.gov/department/board-county-supervisors/brentsville-district-supervisor-tom-gordy",
    [PW_BASE, "https://www.pwcva.gov/department/board-county-supervisors/brentsville-district-supervisor-tom-gordy"],
    "Elected Nov. 7, 2023 to represent the Brentsville Magisterial District. "
    "Previously served on the Prince William County Planning Commission "
    "(Brentsville representative) and was a charter member and first chairman "
    "of the county's Veterans Commission (Brentsville). President, Armed Forces "
    "Marketing Council. Former Senior Strategic Communications Consultant, The "
    "Wexford Group/CACI, supporting the Joint IED Defeat Organization; former "
    "Communications Director, Defense Policy Advisor, and Chief of Staff to two "
    "successive Members of Congress for VA's 2nd District. Commissioned a U.S. "
    "Navy Reserve Public Affairs Officer (Dec. 2002); mobilized to active duty "
    "March 2009-Feb. 2010, deployed to Iraq as Legislative Affairs Officer and "
    "Deputy Public Affairs Officer to the Commander, Multi-National Forces-Iraq; "
    "holds the rank of Captain. Served 2013-2015 on the Board of Trustees, "
    "Virginia Veteran Services Foundation.",
    education="B.B.A., University of Louisiana at Monroe; M.A., Regent University.",
    religion="Elder, board member, and teacher, Grace Life Community Church -- stated directly on his "
             "official county bio.",
    extra_note="VPAP bot-walled for his name on this pass; not pursued per the no-captcha-solving rule "
               "-- marked Unknown rather than guessed.",
))

NEW.append(rec(
    "Yesli Vega", "yesli-vega",
    "Board of County Supervisors — Coles District", "Prince William County", "Unknown",
    "assets/photos/va/yesli-vega.jpg",
    "https://www.pwcva.gov/department/board-county-supervisors/coles-district-supervisor-yesli-vega",
    [PW_BASE, "https://www.pwcva.gov/department/board-county-supervisors/coles-district-supervisor-yesli-vega"],
    "Military wife, mother, former police officer, and former Prince William "
    "County Sheriff's Deputy. Born in Texas; moved to Northern Virginia at age "
    "five. Served as a Patrol Officer with the Alexandria, VA, Police Department "
    "and the Manassas Park Police Department; Field Training Officer, certified "
    "Hostage Negotiator, and member of the Crisis Intervention Team. In 2012, "
    "temporarily left law enforcement to accompany her U.S. Army-veteran husband "
    "Rene and their two children during his deployment to South Korea. Mentor to "
    "at-risk youth via the Cal Ripken Foundation's 'Badges for Baseball' "
    "program; coached her daughter's youth soccer; volunteered with Special "
    "Olympics and Santa Cops.",
    education="Graduate, American Military University and the Northern Virginia Criminal Justice "
              "Academy; Master of Public Administration, Virginia Commonwealth University.",
    extra_note="Her own official bio page does not state the year she was first elected or re-elected "
               "to the Board; not stated here rather than guessed. (She is a familiar statewide name "
               "from her 2022 run for VA's 7th Congressional District, which is a separate race from "
               "this county-supervisor seat.) VPAP bot-walled for her name on this pass.",
))

NEW.append(rec(
    "George Stewart", "george-stewart-gainesville",
    "Board of County Supervisors — Gainesville District", "Prince William County", "D",
    "assets/photos/va/george-stewart-gainesville.jpg",
    "https://www.pwcva.gov/department/board-county-supervisors/gainesville-district-supervisor-george-stewart",
    [PW_BASE, "https://www.pwcva.gov/department/board-county-supervisors/gainesville-district-supervisor-george-stewart"],
    "New York City native; enlisted in the U.S. Navy two days after high-school "
    "graduation in 1986 (trained in aviation electronics; served honorably until "
    "1991). Moved to Vancouver, BC and founded a business, serving on the "
    "Vancouver Board of Trade; returned to NYC in 1994 and worked on Wall Street "
    "(financial consultant, Merrill Lynch; proprietary trader, the Schonfeld "
    "Group). Served on the NYPD 47th Precinct Community Council board; member, "
    "NYC Citizens Police Academy Alumni Association; Thruway and (Secretary) "
    "Dominion Valley Homeowners Associations; Potomac and Rappahannock "
    "Transportation Commission (PRTC); Vice President, Redeemer Evangelical "
    "Lutheran Church Board of Trustees.",
    religion="Vice President, Board of Trustees, Redeemer Evangelical Lutheran Church -- stated "
             "directly on his official county bio.",
    extra_note="Listed on his official bio as Vice Chair, Gainesville Democratic Committee -- party "
               "set to D on that basis (VPAP bot-walled his name on this pass, not pursued further).",
))

NEW.append(rec(
    "Victor S. Angry", "victor-s-angry",
    "Board of County Supervisors — Neabsco District (Vice Chair)", "Prince William County", "Unknown",
    "assets/photos/va/victor-s-angry.jpg",
    "https://www.pwcva.gov/department/board-county-supervisors/neabsco-district-supervisor-victor-s-angry",
    [PW_BASE, "https://www.pwcva.gov/department/board-county-supervisors/neabsco-district-supervisor-victor-s-angry"],
    "Won a Feb. 2019 special election to complete the term of the prior Neabsco "
    "District Supervisor -- the first African American Supervisor on the Board "
    "of County Supervisors; ran unopposed Nov. 2019 to begin his first full "
    "4-year term in 2020; ran unopposed again in November 2023, beginning his "
    "current term in 2024. Born 1968, Altamonte Springs, FL. Enlisted in the "
    "U.S. Army June 1986; served over 23 years, rising from Private to Command "
    "Sergeant Major; in 2009 served as Interim Command Sergeant Major of the "
    "entire Army National Guard (368,200+ Soldiers), the first African American "
    "to hold that position; awarded two Legions of Merit; retired April 2011. "
    "Active member, Dale City Volunteer Fire Department since 2011 (Public "
    "Education Coordinator from 2012); serving his third 4-year term on the "
    "Department's Board of Directors.",
    extra_note="VPAP bot-walled for his name on this pass; not pursued per the no-captcha-solving rule "
               "-- marked Unknown rather than guessed.",
))

NEW.append(rec(
    "Kenny A. Boddye", "kenny-a-boddye",
    "Board of County Supervisors — Occoquan District", "Prince William County", "Unknown",
    "assets/photos/va/kenny-a-boddye.jpg",
    "https://www.pwcva.gov/department/board-county-supervisors/occoquan-district-supervisor-kenny-boddye",
    [PW_BASE, "https://www.pwcva.gov/department/board-county-supervisors/occoquan-district-supervisor-kenny-boddye"],
    "Serving on the Board of County Supervisors (Occoquan District) since "
    "January 2020. Began his civic involvement as a teenage Election Day "
    "volunteer; advocacy on criminal justice reform, healthcare, climate action, "
    "and mental health. Represents Prince William on PRTC/OmniRide, the Northern "
    "Virginia Regional Commission, and the Metropolitan Washington Council of "
    "Governments (as of 2024, Chair of COG's Air Quality Control Committee and "
    "Vice Chair of its Chesapeake Bay Policy Committee); member, the county's "
    "Audit Committee and Joint Audit Committee. Assistant Vice President for "
    "Administration, Kevin Davis Insurance.",
    education="B.A., Political Science, Georgetown University.",
    extra_note="VPAP bot-walled for his name on this pass; not pursued per the no-captcha-solving rule "
               "-- marked Unknown rather than guessed.",
))

NEW.append(rec(
    "Andrea O. Bailey", "andrea-o-bailey",
    "Board of County Supervisors — Potomac District", "Prince William County", "Unknown",
    "assets/photos/va/andrea-o-bailey.jpg",
    "https://www.pwcva.gov/department/board-county-supervisors/potomac-district-supervisor-andrea-o-bailey",
    [PW_BASE, "https://www.pwcva.gov/department/board-county-supervisors/potomac-district-supervisor-andrea-o-bailey"],
    "Entering her second term as Potomac District Supervisor (first elected Nov. "
    "2019, re-elected Nov. 2023). Serves on the Potomac Rappahannock "
    "Transportation Council, the Virginia Railway Express, the Metropolitan "
    "Washington COG Executive Board, the Northern Virginia Regional Council, and "
    "VACo's Health and Human Services/Transportation/Education committees. "
    "Military spouse for 23 years; corporate leader for 20 years; small-business "
    "owner for 10+ years; active executive-board member, Boys and Girls Club of "
    "Greater Washington (Prince William); lifetime member, Alpha Kappa Alpha "
    "Sorority, Inc.; charter member, Prince William County National Coalition of "
    "100 Black Women, Inc.; past Executive Committee member, Prince William "
    "County NAACP.",
    education="M.S., Human Resource Management and Development, National-Louis University; B.S., Media "
              "Studies, Webster University. Certified County Supervisor, Virginia Association of "
              "Counties.",
    religion="Leader and teacher, First Mt. Zion Baptist Church, since 2002 -- stated directly on her "
             "official county bio.",
    extra_note="VPAP bot-walled for her name on this pass; not pursued per the no-captcha-solving rule "
               "-- marked Unknown rather than guessed.",
))

NEW.append(rec(
    "Jeannie LaCroix", "jeannie-lacroix",
    "Board of County Supervisors — Woodbridge District", "Prince William County", "Unknown",
    "assets/photos/va/jeannie-lacroix.jpg",
    "https://www.pwcva.gov/department/board-county-supervisors/woodbridge-district-supervisor",
    [PW_BASE, "https://www.pwcva.gov/department/board-county-supervisors/woodbridge-district-supervisor"],
    "Woodbridge District Supervisor; has lived in Woodbridge for 13 years, and "
    "in Northern Virginia her whole life. 30+ years as a small-business owner; "
    "now a Realtor. Led the Neighborhood Watch program in Belmont Bay; served on "
    "the county's Animal Advisory Committee; worked with local HOAs. Policy "
    "focus: neighborhood cleanliness and upkeep, smart growth, neighborhood "
    "safety, and affordability/responsible budgeting.",
    extra_note="Her official bio page gives no election date, and unlike every other Prince William "
               "member her bio-page URL carries no personal name (just '/woodbridge-district-supervisor'), "
               "unlike the named-URL pattern every other PWC member has -- a sign she is a recent "
               "addition to the board; her official photo asset is also dated May 2026 on the county's "
               "own site. Ballotpedia's Prince William County 2026-elections page lists a March 10, "
               "2026 county special election but does not name the office or winner in the portion "
               "fetched this pass. She is confirmed sitting because the county's own live roster page "
               "lists her today (Dec. 5, 2026) as the Woodbridge District Supervisor; the exact date "
               "she took office is inferred, not verified, and flagged here rather than guessed as a "
               "hard fact. VPAP bot-walled for her name on this pass.",
))

# ---------------------------------------------------------------------------
# LOUDOUN COUNTY BOARD OF SUPERVISORS (9 members)
# ---------------------------------------------------------------------------
LD_BASE = "https://www.loudoun.gov/86/Board-of-Supervisors"

NEW.append(rec(
    "Phyllis J. Randall", "phyllis-j-randall",
    "Board of Supervisors — Chair At-Large", "Loudoun County", "Unknown",
    "assets/photos/va/phyllis-j-randall.jpg",
    "https://www.loudoun.gov/2223/Chair-Phyllis-J-Randall",
    [LD_BASE, "https://www.loudoun.gov/2223/Chair-Phyllis-J-Randall"],
    "First elected Chair at-Large of the Loudoun County Board of Supervisors in "
    "November 2015; re-elected 2019 and 2023 -- the first time in Virginia "
    "history a person of color was elected Chair of a county board. Chair, "
    "Northern Virginia Transportation Authority; serves on the Metropolitan "
    "Washington Council of Governments board of directors; Board of Directors "
    "member, UVA's Sorensen Institute for Political Leadership (2005 graduate). "
    "2025-26 class member, Leadership Greater Washington.",
    extra_note="VPAP bot-walled for her name on this pass; not pursued per the no-captcha-solving rule "
               "-- marked Unknown rather than guessed.",
))

NEW.append(rec(
    "Michael R. Turner", "michael-r-turner",
    "Board of Supervisors — Ashburn District (Vice Chair)", "Loudoun County", "Unknown",
    "assets/photos/va/michael-r-turner.jpg",
    "https://www.loudoun.gov/ashburn",
    [LD_BASE, "https://www.loudoun.gov/ashburn"],
    "Elected to represent the Ashburn District in November 2019; reelected "
    "2023; elected by fellow Board members to serve as Vice Chair in 2025. Vice "
    "Chair, Board's Transportation and Land Use Committee; represents Loudoun "
    "on the National Capital Region Transportation Planning Board. As of July "
    "2025, Chair of the National Association of Counties' Energy, Environment, "
    "and Land Use steering committee; also Chair of the Virginia Association of "
    "Counties' Environment, Energy, and Land Use committee. Known for his white "
    "paper on data-center growth and regional energy constraints.",
    education="1973 graduate, U.S. Air Force Academy.",
    extra_note="VPAP bot-walled for his name on this pass; not pursued per the no-captcha-solving rule "
               "-- marked Unknown rather than guessed.",
))

NEW.append(rec(
    "Juli E. Briskman", "juli-e-briskman",
    "Board of Supervisors — Algonkian District", "Loudoun County", "Unknown",
    "assets/photos/va/juli-e-briskman.jpg",
    "https://www.loudoun.gov/Algonkian",
    [LD_BASE, "https://www.loudoun.gov/Algonkian"],
    "Elected to represent the Algonkian District in 2019; reelected 2023; "
    "elected by fellow Board members to serve as Vice Chair for 2024. Chaired "
    "the Board's Finance/Government Operations and Economic Development "
    "Committee for two years; serves on the Joint Board and School Board "
    "Committee, the Potomac Watershed Roundtable, the Northern Virginia "
    "Transportation Commission, and VACo. Began her career in journalism and "
    "communications, incl. service overseas with the U.S. Department of State; "
    "later worked in early-childhood education access and as a fitness "
    "instructor. Community volunteer with LCPS, the Algonkian Running Club, the "
    "River Crest Riptide Swim Team, Boy Scouts, Girl Scouts, and Galilee United "
    "Methodist Church.",
    education="B.A., Journalism, Ohio State University; M.B.A., Johns Hopkins University.",
    religion="Volunteer with Galilee United Methodist Church -- stated on her official county bio among "
             "her community-volunteer affiliations; not confirmed as her personal house of worship, so "
             "not entered as a bare 'Methodist' religion claim.",
    extra_note="VPAP bot-walled for her name on this pass; not pursued per the no-captcha-solving rule "
               "-- marked Unknown rather than guessed.",
))

NEW.append(rec(
    "Sylvia R. Glass", "sylvia-r-glass",
    "Board of Supervisors — Broad Run District", "Loudoun County", "Unknown",
    "assets/photos/va/sylvia-r-glass.jpg",
    "https://www.loudoun.gov/broadrun",
    [LD_BASE, "https://www.loudoun.gov/broadrun"],
    "Elected to represent the Broad Run District in November 2019; reelected "
    "2023. Special-education teacher's assistant at a Loudoun County Public "
    "Schools elementary school in Ashburn; previously a special-education "
    "teacher and cafeteria monitor with LCPS; prior career in accounting "
    "(Defense Contract Audit Agency, Trollinger and Co.) and real estate "
    "(ReMax). Member, Loudoun Education Association; active with LCPS's "
    "Minority Student Achievement Advisory Committee, the NAACP Education "
    "Committee, and the Loudoun chapter of Moms Demand Action; former president, "
    "her sons' elementary-school PTO.",
    education="B.A., Accounting and Economics, Bowie State University; M.A., Special Education, George "
              "Mason University.",
    extra_note="VPAP bot-walled for her name on this pass; not pursued per the no-captcha-solving rule "
               "-- marked Unknown rather than guessed.",
))

NEW.append(rec(
    "Caleb A. Kershner", "caleb-a-kershner",
    "Board of Supervisors — Catoctin District", "Loudoun County", "Unknown",
    "assets/photos/va/caleb-a-kershner.jpg",
    "https://www.loudoun.gov/catoctin",
    [LD_BASE, "https://www.loudoun.gov/catoctin"],
    "Elected to represent the Catoctin District in November 2019; reelected "
    "2023. Serves on the Board's Transportation and Land Use Committee and the "
    "Loudoun County Agricultural District Advisory Committee; represents "
    "Loudoun on the Coalition of Loudoun Towns and the Annexation Area "
    "Development Policy Committee. Attorney, partner at Simms Showers, LLP "
    "(Leesburg). Native of Frederick, MD, raised on a farm; moved to Loudoun in "
    "1995, working for the Home School Legal Defense Association in Purcellville "
    "as director of federal relations. Assistant Commonwealth's Attorney in "
    "Loudoun County, prosecuting criminal cases 2005-2009. Officer, board of "
    "directors, Loudoun County Fair and Associates; member, Lovettsville-"
    "Waterford Ruritans.",
    education="B.A., Finance (with honors), George Mason University, 2001; J.D., George Mason "
              "University, 2005.",
    religion="Attends Cornerstone Chapel, Leesburg, with his wife and children -- stated directly on "
             "his official county bio.",
    extra_note="VPAP bot-walled for his name on this pass; not pursued per the no-captcha-solving rule "
               "-- marked Unknown rather than guessed.",
))

NEW.append(rec(
    "Matthew F. Letourneau", "matthew-f-letourneau",
    "Board of Supervisors — Dulles District", "Loudoun County", "Unknown",
    "assets/photos/va/matthew-f-letourneau.jpg",
    "https://www.loudoun.gov/2269/Dulles-Supervisor-Matthew-F-Letourneau",
    [LD_BASE, "https://www.loudoun.gov/2269/Dulles-Supervisor-Matthew-F-Letourneau"],
    "The most senior member of the Board: first elected to represent the Dulles "
    "District in 2011; reelected 2015, 2019, and 2023. Led infrastructure "
    "projects across Dulles South incl. Arcola Boulevard, Route 606 widening, "
    "Loudoun County Parkway expansion, Braddock Road improvements, the Dulles "
    "South Recreation and Community Center, Hanson Park, the Gum Spring Library, "
    "and several new schools. Member, Board's Finance, Government Operations and "
    "Economic Development Committee; chaired it 2015-2021 and again in 2024 "
    "(during which the county maintained its 'AAA' bond ratings). Chaired the "
    "Board's Economic Development Committee 2011-2015, leading a major "
    "restructuring that won a 'Gold Award' as Economic Development Organization "
    "of the Year.",
    extra_note="VPAP bot-walled for his name on this pass; not pursued per the no-captcha-solving rule "
               "-- marked Unknown rather than guessed.",
))

NEW.append(rec(
    "Kristen C. Umstattd", "kristen-c-umstattd",
    "Board of Supervisors — Leesburg District", "Loudoun County", "Unknown",
    "assets/photos/va/kristen-c-umstattd.jpg",
    "https://www.loudoun.gov/2277/Leesburg-Supervisor-Kristen-C-Umstattd",
    [LD_BASE, "https://www.loudoun.gov/2277/Leesburg-Supervisor-Kristen-C-Umstattd"],
    "Elected to represent the Leesburg District on the Board of Supervisors in "
    "November 2015; reelected 2019 and 2023. Serves on the Board's Finance/"
    "Government Operations and Economic Development Committee and the "
    "Annexation Area Development Policy Committee. Previously served on the "
    "Leesburg Town Council 1992-2016, incl. as Mayor 2002-2016. Native of "
    "Philadelphia, PA; moved to Virginia in 1981 while on active duty as a "
    "Lieutenant in the U.S. Naval Reserve, later translating Soviet naval "
    "documents from Russian for the U.S. intelligence community before joining "
    "the CIA. Past President, Virginia Association of Planning District "
    "Commissions; past Chair, Northern Virginia Regional Commission and the "
    "Towns' Association of Northern Virginia; past Commander, American Legion "
    "Post 34; Trustee, Journey Through Hallowed Ground.",
    education="B.A., Russian and East European Studies, magna cum laude and Phi Beta Kappa, Yale "
              "University; J.D., Yale Law School; Certificate in Chinese Studies, Cheng-chi University, "
              "Taiwan.",
    extra_note="VPAP bot-walled for her name on this pass; not pursued per the no-captcha-solving rule "
               "-- marked Unknown rather than guessed.",
))

NEW.append(rec(
    "Laura A. TeKrony", "laura-a-tekrony",
    "Board of Supervisors — Little River District", "Loudoun County", "Unknown",
    "assets/photos/va/laura-a-tekrony.jpg",
    "https://www.loudoun.gov/5968/Little-River-District-Supervisor-Laura-A",
    [LD_BASE, "https://www.loudoun.gov/5968/Little-River-District-Supervisor-Laura-A"],
    "Elected to represent the Little River District in November 2023. Chairs "
    "the Board's Transportation and Land Use Committee; member, Joint Board and "
    "School Board Committee; one of Loudoun's representatives on the "
    "Metropolitan Washington COG board (Vice Chair, its Food and Agriculture "
    "Regional Member Policy Committee) and on the Coalition of Loudoun Towns. "
    "Prior to her election, served as a legislative aide to Board Chair Phyllis "
    "Randall, where she wrote several Board Member Initiatives, including the "
    "one that created the Loudoun County Environmental Commission and the "
    "Source Water Protection Board Member Initiative (permanent 500-foot "
    "protection buffer along scenic rivers, reservoirs, and watersheds).",
    extra_note="VPAP bot-walled for her name on this pass; not pursued per the no-captcha-solving rule "
               "-- marked Unknown rather than guessed.",
))

NEW.append(rec(
    "Koran T. Saines", "koran-t-saines",
    "Board of Supervisors — Sterling District", "Loudoun County", "Unknown",
    "assets/photos/va/koran-t-saines.jpg",
    "https://www.loudoun.gov/sterling",
    [LD_BASE, "https://www.loudoun.gov/sterling"],
    "First elected to represent the Sterling District in November 2015; "
    "reelected November 2019 and 2023; elected by fellow Board members to serve "
    "as Vice Chair from January 2020 through December 31, 2023. His 2015 "
    "election made him one of the first two African American supervisors in the "
    "county's history. Chairs the Board's Finance/Government Operations and "
    "Economic Development Committee; represents Loudoun on the Northern "
    "Virginia Manpower Consortium Workforce Investment Board and the Northern "
    "Virginia Regional Commission; chaired COG's Climate Energy and Environment "
    "Policy Committee 2022-2023. Sterling native; graduate of Broad Run High "
    "School. Nearly 20 years of talent-acquisition/HR experience.",
    education="B.A., Human Resource Management, Indiana Institute of Technology.",
    extra_note="VPAP bot-walled for his name on this pass; not pursued per the no-captcha-solving rule "
               "-- marked Unknown rather than guessed.",
))

# ---------------------------------------------------------------------------
# FAIRFAX COUNTY BOARD OF SUPERVISORS (10 members)
# ---------------------------------------------------------------------------
FX_BASE = "https://www.fairfaxcounty.gov/boardofsupervisors/"

NEW.append(rec(
    "Jeffrey C. McKay", "jeffrey-c-mckay",
    "Board of Supervisors — Chairman, At-Large", "Fairfax County", "D",
    "assets/photos/va/jeffrey-c-mckay.jpg",
    "https://www.fairfaxcounty.gov/chairman",
    [FX_BASE, "https://www.fairfaxcounty.gov/chairman/about-chairman-mckay",
     "https://www.vpap.org/donors/125073-mckay-for-fairfax-county-board-of-supervisors-jeffrey/"],
    "Lifelong Fairfax County resident, raised on the Route One Corridor in "
    "Franconia District. Chief of staff to then-Supervisor Dana Kauffman for 12 "
    "years before winning election as Franconia District Supervisor in November "
    "2007; elected Board Chairman in 2019. Former Chair of the Board's "
    "Legislative and Transportation committees; currently chairs the Budget "
    "Committee. Serves on the DMVMoves Task Force, the Northern Virginia "
    "Transportation Authority, the Metropolitan Washington Council of "
    "Governments, the Inova Health Systems board, and (past president) the "
    "Virginia Association of Counties board; twice chaired the Northern "
    "Virginia Transportation Commission; four years on the WMATA board. Named "
    "Citizen of the Year 2019 by the Mount Vernon-Springfield Chamber of "
    "Commerce; 2020 Sustainability Champion Legacy Award, Faith Alliance for "
    "Climate Solutions.",
    education="Graduate, Woodlawn Elementary School, Walt Whitman Middle School, and Bishop Ireton High "
              "School; B.S., Public Administration and Political Science, James Madison University; "
              "graduate, UVA Sorensen Institute for Political Leadership.",
    extra_note="His own department bio page (fairfaxcounty.gov/chairman/about-chairman-mckay) carries "
               "no photo -- checked, not guessed; portrait used is cropped from the county's own "
               "'Board of Supervisors Members & Districts' flyer (January 2024 publication, PDF-derived "
               "JPEG hosted at fairfaxcounty.gov/boardofsupervisors), which still lists him correctly "
               "as Chairman.",
))

NEW.append(rec(
    "Kathy L. Smith", "kathy-l-smith",
    "Board of Supervisors — Sully District (Vice-Chairman)", "Fairfax County", "Unknown",
    "assets/photos/va/kathy-l-smith.jpg",
    "https://www.fairfaxcounty.gov/sully/",
    [FX_BASE, "https://www.fairfaxcounty.gov/sully/about-supervisor-smith"],
    "Has represented the Sully District on the Board of Supervisors since "
    "January 2016; currently Vice Chair of the Board and Chair of the Land Use "
    "Policy Committee. Career educator before public service: PTA President and "
    "Chair of the Fairfax County School Board. Taught first grade in New Jersey "
    "and second grade at an international school in Saudi Arabia. Elected to "
    "the Fairfax County School Board as the Sully District representative in "
    "2002; voted Chair of the School Board three times across her 14-year "
    "tenure there.",
    education="B.A., Sociology and Elementary Education, Muhlenberg College.",
    extra_note="VPAP has no candidate-committee record under 'Kathy Smith' tied to Fairfax/Sully as of "
               "this pass -- marked Unknown rather than guessed. Portrait is her own official photo on "
               "her Sully District bio page ('Supervisor Smith Picture.png').",
))

NEW.append(rec(
    "Rachna Sizemore Heizer", "rachna-sizemore-heizer",
    "Board of Supervisors — Braddock District", "Fairfax County", "D",
    "assets/photos/va/rachna-sizemore-heizer.jpg",
    "https://www.fairfaxcounty.gov/braddock",
    [FX_BASE, "https://www.fairfaxcounty.gov/braddock/about-supervisor-sizemore-heizer",
     "https://www.vpap.org/donors/553286-sizemore-heizer-for-fairfax-county-supervisor-rachna/"],
    "Sworn in as Braddock District Supervisor in December 2025 -- the first "
    "Asian American elected to the Fairfax County Board of Supervisors, "
    "succeeding James R. Walkinshaw (who won the 2025 special election for "
    "Virginia's 11th Congressional District following Rep. Gerry Connolly's "
    "death). Chairs the Board's Housing Committee and Health and Human Services "
    "Committee; Vice Chair, Environmental Committee; liaison to the Successful "
    "Children and Youth Policy Team; Chair, GMU Fairfax Campus and Community "
    "Advisory Board; Commissioner, Northern Virginia Transportation Commission "
    "and Northern Virginia Regional Commission; Board representative, Virginia "
    "Railway Express Operations Board. Served nearly six years on the Fairfax "
    "County School Board (at-large, then Braddock District representative); "
    "lawyer, college professor (five years at George Mason University), and "
    "disability-justice advocate; formerly practiced complex corporate and "
    "employment law (large-scale M&A). Chaired the School Board's Budget "
    "Committee; previously its Chair and Vice Chair.",
    education="B.A., Political Economy, University of California, Berkeley; J.D., University of "
              "California, Berkeley.",
    extra_note="Confirms the task's flagged Braddock turnover: the county's own January-2024 'Board of "
               "Supervisors Members & Districts' flyer still names James R. Walkinshaw for Braddock; "
               "the live board roster and her own dedicated bio page (added since) confirm Sizemore "
               "Heizer is the current sitting member.",
))

NEW.append(rec(
    "James N. Bierman, Jr.", "james-n-bierman-jr",
    "Board of Supervisors — Dranesville District", "Fairfax County", "D",
    "assets/photos/va/james-n-bierman-jr.jpg",
    "https://www.fairfaxcounty.gov/dranesville/",
    [FX_BASE, "https://www.fairfaxcounty.gov/dranesville/about-supervisor-bierman",
     "https://www.vpap.org/donors/449128-bierman-for-fairfax-board-of-supervisors-jimmy/"],
    "('Jimmy') Born and raised in McLean, in the Dranesville District he now "
    "represents. After Williams College and Stanford Law School, worked on "
    "healthcare reform at Families USA, clerked for a federal judge, and "
    "practiced as a litigator before joining the federal government as an "
    "attorney-advisor at the Department of Homeland Security during the "
    "Biden-Harris Administration. Pro bono work for advocacy organizations and "
    "direct-service providers, individuals with disabilities, undocumented "
    "immigrants, and indigent defendants; associate trustee, Washington "
    "Lawyers' Committee for Civil Rights and Urban Affairs. Served on the "
    "Fairfax County Police Civilian Review Panel, incl. as chair 2021-2022.",
    education="B.A., Williams College; J.D., Stanford Law School.",
    extra_note="His own bio page's only photo is a candid shot of him taking the oath of office "
               "(alt text: 'Supervisor Bierman taking the oath of office'); cropped tightly to just him "
               "(no studio headshot exists on the page -- checked, not guessed). Exact election date "
               "not stated on his own bio page; not guessed here.",
))

NEW.append(rec(
    "Rodney L. Lusk", "rodney-l-lusk",
    "Board of Supervisors — Franconia District", "Fairfax County", "D",
    "assets/photos/va/rodney-l-lusk.jpg",
    "https://www.fairfaxcounty.gov/franconia/",
    [FX_BASE, "https://www.fairfaxcounty.gov/franconia/about-supervisor-lusk",
     "https://www.vpap.org/donors/328144-lusk-for-fairfax-county-supervisor-rodney/"],
    "Sworn in as Franconia District Supervisor (formerly the Lee District) in "
    "January 2020 -- the first African American male elected to the Fairfax "
    "County Board of Supervisors. Chairs the Board's Safety and Security "
    "Committee; Vice Chair, Health and Human Services and Housing Committees; "
    "Immediate Past Chairman and current member, Metropolitan Washington "
    "Council of Governments board; member, Northern Virginia Regional "
    "Commission. Prior to election, 30 years as a Fairfax County employee, "
    "incl. delivering human services along the Richmond Highway Corridor, "
    "staffing two former Board members, and serving as National Marketing "
    "Director for the Fairfax County Economic Development Authority; former "
    "member, Fairfax County Planning Commission and Park Authority board. "
    "Launched the Workforce Innovation Skills Hub (W.I.S.H.) at the Hybla "
    "Valley Community Center; authored the Board Matter creating the "
    "Co-Responder Program (pairing a police officer with a mental-health "
    "clinician).",
    extra_note="His own bio page's only photo (hosted under the legacy 'lee' district path) is a wide "
               "action shot of him speaking at a podium at a community event, alt text 'Supervisor Lusk "
               "Speaking'; cropped to just him (no studio headshot exists on the page -- checked, not "
               "guessed).",
))

NEW.append(rec(
    "Walter L. Alcorn", "walter-l-alcorn",
    "Board of Supervisors — Hunter Mill District", "Fairfax County", "D",
    "assets/photos/va/walter-l-alcorn.jpg",
    "https://www.fairfaxcounty.gov/huntermill/",
    [FX_BASE, "https://www.fairfaxcounty.gov/huntermill/about-supervisor-alcorn",
     "https://www.vpap.org/donors/331045-alcorn-for-fairfax-county-supervisor-walter/"],
    "Served his first term as Hunter Mill District Supervisor 2020-2023; "
    "elected to a second term beginning Jan. 1, 2024. Lived in the Hunter Mill "
    "District for almost 30 years (Town of Vienna, then Reston since 1996). "
    "Worked for the Providence District Supervisor for four years after "
    "graduating UVA, then pursued an environmental career. Served 16 years on "
    "the Fairfax County Planning Commission (led the school-proffer policy, "
    "workforce-housing policy, and Tysons re-planning initiatives), then two "
    "years on the Park Authority Board. Led the 2023 update to the Reston "
    "Comprehensive Plan; chairs the Board's Older Adults Committee; champion of "
    "pedestrian/bicycle safety, affordable housing, and the public-safety "
    "co-responder model.",
    education="University of Virginia.",
    extra_note="His own bio page carries no photo (only the county seal icon) -- checked, not guessed; "
               "portrait used is cropped from the county's official 'Board of Supervisors Members & "
               "Districts' flyer, which still lists him correctly for Hunter Mill.",
))

NEW.append(rec(
    "Andres F. Jimenez", "andres-f-jimenez",
    "Board of Supervisors — Mason District", "Fairfax County", "D",
    "assets/photos/va/andres-f-jimenez.jpg",
    "https://www.fairfaxcounty.gov/mason/",
    [FX_BASE, "https://ballotpedia.org/Andres_Jimenez"],
    "Represents the Mason District on the Fairfax County Board of Supervisors. "
    "Ran unsuccessfully for the Virginia House of Delegates (District 38) in "
    "2019, losing the Democratic primary to incumbent Kaye Kory.",
    extra_note="His Mason District's 'About Supervisor Jimenez' bio page returns a 404 on the county's "
               "own site as of this pass (checked the homepage's own nav links and several URL "
               "patterns; none resolved) -- background here is limited to what Ballotpedia's 2019 "
               "House-of-Delegates-race page documents, plus his current title/district from the main "
               "Board of Supervisors roster page, which does list him today. Portrait is cropped from "
               "the county's official 'Board of Supervisors Members & Districts' flyer (his own "
               "district page carries no photo and the 'About' page is broken). Party D confirmed by "
               "the 2019 Ballotpedia primary record (he ran as a Democrat), not by a current-cycle VPAP "
               "committee page.",
))

NEW.append(rec(
    "Daniel G. Storck", "daniel-g-storck",
    "Board of Supervisors — Mount Vernon District", "Fairfax County", "Unknown",
    "assets/photos/va/daniel-g-storck.jpg",
    "https://www.fairfaxcounty.gov/mountvernon/",
    [FX_BASE, "https://www.fairfaxcounty.gov/mountvernon/about-supervisor-storck"],
    "Began his first term on the Board of Supervisors Jan. 1, 2016; now in his "
    "third term as Mount Vernon District Supervisor. Led the Fairfax Green "
    "Initiatives; Embark and revitalization of Richmond Highway; Strategic "
    "Economic Development Taskforce; Tourism Taskforce; Infill Development "
    "Taskforce; Lorton Visioning 2040; Environmental Advisory Committee; Joint "
    "Board/School Board Environmental Taskforce; renovation of Original Mount "
    "Vernon High School; and construction of the new Lorton Community Center/"
    "Library/Park, Lorton Police Station and Animal Shelter, Mount Vernon Rec "
    "Center, and Penn Daw/Beacon Hill Fire Station. Chairs the Board's Economic "
    "Initiatives Committee, Economic Advisory Commission, and Audit Committee; "
    "serves on interjurisdictional committees with Alexandria, DC, Fort Belvoir, "
    "and Prince William; the Northern Virginia Transportation Commission; and "
    "the Virginia Railway Express Board (Executive Committee, Treasurer).",
    extra_note="His own bio page's only photo is a wide swearing-in ceremony shot (alt text "
               "'Inauguration'), cropped to just him with hand raised taking the oath (no studio "
               "headshot exists on the page -- checked, not guessed). VPAP bot-walled for his name on "
               "this pass; not pursued per the no-captcha-solving rule -- marked Unknown.",
))

NEW.append(rec(
    "Dalia A. Palchik", "dalia-a-palchik",
    "Board of Supervisors — Providence District", "Fairfax County", "Unknown",
    "assets/photos/va/dalia-a-palchik.jpg",
    "https://www.fairfaxcounty.gov/providence/",
    [FX_BASE, "https://www.fairfaxcounty.gov/providence/about-supervisor-palchik"],
    "Has represented the Providence District on the Board of Supervisors since "
    "2020. Native of Argentina; graduate of Fairfax County Public Schools. "
    "Chairs the Board's Environmental Committee; Vice Chair, Budget Policy and "
    "Older Adults Committees; represents the county on the Northern Virginia "
    "Transportation Commission, the Successful Children and Youth Policy Team, "
    "the Fairfax Food Council, and COG's Food and Agriculture and Climate, "
    "Energy and Environmental policy committees. Attended Mantua Elementary, "
    "Frost Middle, and graduated Thomas Jefferson High School for Science and "
    "Technology. Before the Board, served as the Providence District "
    "representative on the Fairfax County School Board; career includes world-"
    "language teacher, medical interpreter, and microfinance/communications "
    "specialist.",
    education="B.A., Anthropology and French, Tufts University; post-baccalaureate pre-medical program, "
              "Johns Hopkins University.",
    extra_note="Her own bio page carries no photo (only the county seal icon) -- checked, not guessed; "
               "portrait used is cropped from the county's official 'Board of Supervisors Members & "
               "Districts' flyer, which still lists her correctly for Providence. VPAP bot-walled for "
               "her name on this pass; not pursued per the no-captcha-solving rule -- marked Unknown.",
))

NEW.append(rec(
    "Pat Herrity", "pat-herrity",
    "Board of Supervisors — Springfield District", "Fairfax County", "Unknown",
    "assets/photos/va/pat-herrity.jpg",
    "https://www.fairfaxcounty.gov/springfield/",
    [FX_BASE, "https://www.fairfaxcounty.gov/springfield/supervisor-pat-herritys-biography"],
    "Represents the Springfield District on the Board of Supervisors; 40+ years "
    "of business, sports, and civic community leadership. Lifelong Fairfax "
    "County resident; attended St. Bernadette's grade school in Springfield and "
    "graduated West Springfield High School. Held senior management positions, "
    "incl. Chief Financial Officer and Chief Operating Officer, at local "
    "government-contracting and technology companies. Son of former Fairfax "
    "County Board of Supervisors Chairman Jack Herrity. Recognized by the "
    "Northern Virginia Technology Council, the Fairfax County Chamber of "
    "Commerce, and other organizations for leadership in business, sports, and "
    "community organizations.",
    education="B.S., Accounting, Virginia Tech.",
    extra_note="His own bio page's photos are both candid event shots (an oath-of-office photo and a "
               "community-event photo); the oath photo was cropped to just him (no studio headshot "
               "exists on the page -- checked, not guessed). VPAP bot-walled for his name on this pass; "
               "not pursued per the no-captcha-solving rule -- marked Unknown.",
))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="write changes (default is dry-run)")
    ap.add_argument("--dry-run", action="store_true", help="explicit dry-run (default behavior)")
    args = ap.parse_args()
    apply = args.apply

    with open(SCORECARD, encoding="utf-8") as f:
        data = json.load(f)

    existing = {(c.get("slug"), c.get("state")) for c in data["candidates"]}
    next_id = max((c.get("id", 0) for c in data["candidates"] if isinstance(c.get("id"), int)), default=0) + 1

    added, skipped = [], []
    for candidate in NEW:
        key = (candidate["slug"], candidate["state"])
        if key in existing:
            skipped.append((candidate["slug"], "exists"))
            continue
        candidate["id"] = next_id
        next_id += 1
        data["candidates"].append(candidate)
        existing.add(key)
        added.append(candidate["slug"])
        print(f"  {'ADD' if apply else 'WOULD-ADD'}: {candidate['name']} ({candidate['slug']}) id={candidate['id']}")

    # Yesli Vega (Coles District, PWC) already has an existing SCORED federal-tier
    # record (id 'yesli-vega-va', jurisdiction 'United States House of
    # Representatives') whose own notes/background already document her as the
    # sitting Coles District Supervisor. Do not add a duplicate local record or
    # touch her scores/notes -- only backfill her photo field, which was an empty
    # string, with the same official portrait used for the rest of this pass.
    photo_patched = False
    for c in data["candidates"]:
        if c.get("slug") == "yesli-vega" and c.get("state") == "VA" and not c.get("photo"):
            c["photo"] = "assets/photos/va/yesli-vega.jpg"
            photo_patched = True
            print("  PHOTO-ONLY PATCH: Yesli Vega (yesli-vega) existing federal-tier record "
                  "-- photo backfilled, no other field touched" if apply else
                  "  WOULD PHOTO-PATCH: Yesli Vega (yesli-vega) existing federal-tier record")

    print(f"\n{'Added' if apply else 'Would add'} {len(added)} record(s). Total after: "
          f"{len(data['candidates']) if apply else len(data['candidates']) + len(added)}")
    if skipped:
        print(f"Skipped {len(skipped)} (already present):")
        for s, why in skipped:
            print(f"  {s}: {why}")
    if photo_patched:
        print("Photo-only patch applied to existing Yesli Vega record.")

    if not apply:
        print("\nDRY RUN -- no file written. Re-run with --apply to write.")
        return

    data.setdefault("meta", {})
    data["meta"]["total_candidates"] = len(data["candidates"])
    data["meta"]["last_updated"] = TODAY

    with open(SCORECARD, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")

    print(f"\nWrote {SCORECARD}. Total candidates: {len(data['candidates'])}")


if __name__ == "__main__":
    main()
