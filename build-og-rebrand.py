#!/usr/bin/env python3
"""Rebuild the usmcmin.com ministry link-preview cards under the 2026-12 name.

Why this script exists
----------------------
The ministry is named "Uniting, Serving, Mentoring, and Counseling Ministries".
Every Open Graph / Twitter card on this site that printed "USMC Ministries" or
"U.S.M.C. Ministries", or that was navy with the retired white-box crest, was
re-cut on 2026-12-19 to the approved look.

Rules baked in here (fleet STANDING-ORDERS §F, brand audit 2026-12-07):
  * the name is always spelled out on a card, never abbreviated;
  * usmcmin.com wears silver on true black -- navy is not a ministry colour
    and must not appear, not even in a gradient;
  * the crest is never redrawn or generated, only composited from the real
    PNG in assets/img (silver mark for .com, gold mark for the two legacy
    cards that advertise usmcmin.org);
  * every card keeps its own subject line, tagline, numbers and claims.

This file does NOT replace build-og-citizen.py (RESOLUTE Citizen cards),
build-og-bow-arrow.py (Bow & Arrow) or the wire photos -- those are out of
scope and untouched. The older build-og-fitness.py and build-og-finance.py are
superseded for the cards listed below; they are left in place for reference.

Text is laid out by headless Chrome so the wording is exact. No image model is
used anywhere in this file.

Run from the repo root:  python3 build-og-rebrand.py
"""
from __future__ import annotations

import base64
import mimetypes
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
IMG = ROOT / "assets" / "img"
OUT = ROOT / "assets" / "og"

MINISTRY = "Uniting, Serving, Mentoring, and Counseling Ministries"

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# Real mark files. Never redrawn.
SILVER_MARK = "logo-on-black.png"        # silver crest, no wordmark
GOLD_MARK = "usmc-official-mark.png"     # gold crest, no wordmark

PALETTES = {
    "silver": dict(accent="#c9ced6", bright="#f1f3f6", glow="rgba(201,206,214,.14)",
                   pill_ink="#111111"),
    "gold": dict(accent="#d4af37", bright="#f4d470", glow="rgba(212,175,55,.16)",
                 pill_ink="#111111"),
}

JPEG_QUALITY = 88
MAX_BYTES = 600_000


def data_uri(name: str) -> str:
    path = IMG / name
    if not path.exists():
        raise FileNotFoundError(path)
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()


def strap_size(text: str) -> int:
    plain = (text.replace("&middot;", ".").replace("&rsquo;", "'")
                 .replace("&amp;", "&").replace("&mdash;", "-"))
    if len(plain) <= 44:
        return 25
    if len(plain) <= 54:
        return 23
    return 21


def headline_size(lines: list[str], caps: bool) -> int:
    longest = max(len(line) for line in lines)
    if caps:
        table = [(16, 54), (20, 48), (26, 42), (32, 36)]
    else:
        table = [(18, 58), (23, 52), (29, 46), (36, 40)]
    for limit, size in table:
        if longest <= limit:
            return size
    return 34 if caps else 36


def build_html(card: dict) -> str:
    m = PALETTES[card.get("metal", "silver")]
    caps = card.get("caps", False)
    lines = card["headline"]
    size = card.get("headline_px") or headline_size(lines, caps)
    crest = card.get("crest", SILVER_MARK)
    crest_h = card.get("crest_h", 380)

    head_css = (
        f"font-size:{size}px;line-height:1.1;font-weight:600;color:{m['bright']};"
        + ("letter-spacing:.035em;text-transform:uppercase;" if caps else "letter-spacing:.008em;")
    )
    head_html = "".join(f"<div>{line}</div>" for line in lines)

    blocks = []
    if card.get("eyebrow"):
        # Brand spellings like "C5iSR" must survive, so those eyebrows opt out of
        # the CSS uppercase transform and are written out in caps by hand.
        style = ' style="text-transform:none"' if card.get("eyebrow_asis") else ""
        blocks.append(f'<div class="eyebrow"{style}>{card["eyebrow"]}</div>')
    blocks.append(f'<div class="headline" style="{head_css}">{head_html}</div>')
    blocks.append('<div class="rule-h"></div>')
    if card.get("strap"):
        blocks.append(
            f'<div class="strap" style="font-size:{strap_size(card["strap"])}px">{card["strap"]}</div>'
        )
    if card.get("blurb"):
        blocks.append(f'<div class="blurb">{card["blurb"]}</div>')
    if card.get("ministry", True):
        blocks.append(f'<div class="ministry">{MINISTRY}</div>')
    if card.get("desk"):
        blocks.append(f'<div class="desk">{card["desk"]}</div>')
    blocks.append(f'<div class="pill">{card["site"]}</div>')

    return f"""<!doctype html><meta charset="utf-8"><style>
html,body{{margin:0;padding:0;background:#000}}
.card{{position:relative;width:1200px;height:630px;background:#000;overflow:hidden;
  font-family:"New York",Georgia,"Iowan Old Style",Palatino,serif;color:#f5f5f5}}
.card:before{{content:"";position:absolute;inset:14px;border:1.5px solid {m['accent']};opacity:.85}}
.mark{{position:absolute;left:14px;top:14px;bottom:14px;width:430px;display:flex;align-items:center;
  justify-content:center;background:radial-gradient(ellipse at center,{m['glow']} 0%,rgba(0,0,0,0) 68%)}}
.mark img{{height:{crest_h}px;width:auto;mix-blend-mode:lighten}}
.rule-v{{position:absolute;left:462px;top:74px;bottom:74px;width:2px;
  background:linear-gradient({m['bright']},{m['accent']});opacity:.9}}
.copy{{position:absolute;left:498px;right:56px;top:0;bottom:0;display:flex;flex-direction:column;
  justify-content:center}}
.eyebrow{{font-family:"Helvetica Neue",Arial,sans-serif;font-size:19px;letter-spacing:.3em;
  text-transform:uppercase;color:{m['accent']};font-weight:600;margin-bottom:16px}}
.rule-h{{height:1.5px;background:{m['accent']};opacity:.7;margin:22px 0 18px;width:100%}}
.strap{{font-family:"Helvetica Neue",Arial,sans-serif;font-weight:700;color:#fff;
  letter-spacing:.02em;line-height:1.25}}
.blurb{{font-family:"Helvetica Neue",Arial,sans-serif;font-size:21px;color:#b9b9b9;margin-top:12px;
  line-height:1.35;max-width:580px}}
.ministry{{font-family:"Helvetica Neue",Arial,sans-serif;font-size:21px;font-weight:600;
  color:{m['accent']};margin-top:22px;letter-spacing:.01em;line-height:1.25}}
.desk{{font-family:"Helvetica Neue",Arial,sans-serif;font-size:17px;color:#9a9a9a;margin-top:5px;
  letter-spacing:.02em}}
.pill{{display:inline-block;margin-top:20px;background:linear-gradient({m['bright']},{m['accent']});
  color:{m['pill_ink']};font-family:"Helvetica Neue",Arial,sans-serif;font-weight:700;font-size:21px;
  padding:9px 22px;border-radius:5px;align-self:flex-start;letter-spacing:.03em}}
</style>
<div class="card">
  <div class="mark"><img src="{data_uri(crest)}"></div>
  <div class="rule-v"></div>
  <div class="copy">{''.join(blocks)}</div>
</div>"""


def render(card: dict, tmpdir: Path) -> Path:
    stem = card["file"].rsplit(".", 1)[0]
    html_path = tmpdir / (stem + ".html")
    html_path.write_text(build_html(card), encoding="utf-8")
    png_path = tmpdir / (stem + ".png")
    proc = subprocess.run(
        [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
         "--force-device-scale-factor=1", "--window-size=1200,630",
         f"--screenshot={png_path}", "file://" + str(html_path)],
        capture_output=True, timeout=180,
    )
    if not png_path.exists():
        raise RuntimeError(f"chrome produced nothing for {card['file']}: {proc.stderr[-400:]!r}")
    return png_path


def save(png_path: Path, dest: Path) -> None:
    if dest.suffix.lower() in (".jpg", ".jpeg"):
        quality = JPEG_QUALITY
        while True:
            Image.open(png_path).convert("RGB").save(dest, "JPEG", quality=quality, optimize=True)
            if dest.stat().st_size <= MAX_BYTES or quality <= 60:
                break
            quality -= 6
    else:
        shutil.copyfile(png_path, dest)


# --------------------------------------------------------------------------
# The cards. Wording carried over verbatim from the card being replaced;
# only the ministry name, the crest and the palette change.
# --------------------------------------------------------------------------
HOME = dict(
    eyebrow="Christ-centered coaching",
    headline=["Uniting, Serving,", "Mentoring, and", "Counseling", "Ministries"],
    caps=True,
    strap="Warriors Equipped. Kingdom Advancing.",
    blurb="Equipping men for life&rsquo;s battles through faith, brotherhood, and biblical coaching.",
    site="usmcmin.com",
    crest=SILVER_MARK,
    crest_h=400,
    ministry=False,
)

FC = dict(site="usmcmin.com", desk="Free Boot Camp", caps=True)
FIT = dict(site="usmcmin.com", desk="Fitness &middot; Coach Moop &middot; Fredericksburg, VA")

CARDS: list[dict] = [
    # --- home card: new name so shares refetch at once, and the old file
    # --- replaced in place because 23 other pages still point at it.
    dict(HOME, file="og-home-2026-12.jpg"),
    dict(HOME, file="og-brain.jpg"),

    # --- the other four navy / retired-crest cards -------------------------
    dict(file="og-bible.jpg", eyebrow="Bible &amp; Devotionals",
         headline=["Biblical Resources"],
         strap="Read, study, and live the Word with the brotherhood.",
         site="usmcmin.com"),
    dict(file="og-books.jpg", eyebrow="Library",
         headline=["Books &amp; Devotionals"],
         strap="Forged in faith. Built for the long fight.",
         site="usmcmin.com"),
    dict(file="og-brotherhood.jpg", eyebrow="Warriors Circle",
         headline=["Brotherhood"],
         strap="Men sharpening men. Marriages, fatherhood, faith.",
         site="usmcmin.com"),
    dict(file="og-coaching.jpg", eyebrow="Coach Moop",
         headline=["Coaching &amp; Counseling"],
         strap="Real coaching for real men. Christ at the center.",
         site="usmcmin.com"),

    # --- Family Captain ----------------------------------------------------
    dict(file="og-family-captain.png", eyebrow="Private Cohort",
         headline=["Family Captain", "AI Boot Camp"], caps=True,
         strap="Husband. Father. Citizen. On mission.",
         blurb="&ldquo;Be on your guard; stand firm in the faith; be courageous; be strong.&rdquo; "
               "&mdash; 1 Cor 16:13",
         site="usmcmin.com/family-captain"),
    dict(FC, file="og-fc-voyage.png", eyebrow="The Family Captain &middot; The Chart",
         headline=["Commissioning"], strap="Seven weeks. Twenty-one tasks."),
    dict(FC, file="og-fc-heartbeat.png", eyebrow="The Family Captain &middot; Cohort",
         headline=["Pacing Prompts"], strap="The circle that keeps the week."),
    dict(FC, file="og-fc-sovereign.png", eyebrow="The Family Captain &middot; Local",
         headline=["Sovereign Stack"], strap="AI that stays on your machine."),
    dict(FC, file="og-fc-tool-setup.png", eyebrow="The Family Captain &middot; Compass",
         headline=["Tool Setup"], strap="Stand the tools up before week one."),
    dict(FC, file="og-fc-week-1.png", eyebrow="The Family Captain &middot; Week 1",
         headline=["Vision"], strap="Write the vision plain."),
    dict(FC, file="og-fc-week-2.png", eyebrow="The Family Captain &middot; Week 2",
         headline=["Body"], strap="Steward the temple."),
    dict(FC, file="og-fc-week-3.png", eyebrow="The Family Captain &middot; Week 3",
         headline=["Spiritual"], strap="Walk with God."),
    dict(FC, file="og-fc-week-4.png", eyebrow="The Family Captain &middot; Week 4",
         headline=["Husbanding"], strap="Lead with love."),
    dict(FC, file="og-fc-week-5.png", eyebrow="The Family Captain &middot; Week 5",
         headline=["Fathering"], strap="Train up your children."),
    dict(FC, file="og-fc-week-6.png", eyebrow="The Family Captain &middot; Week 6",
         headline=["Finance"], strap="Captain of the storehouse."),
    dict(FC, file="og-fc-week-7.png", eyebrow="The Family Captain &middot; Week 7",
         headline=["Sabbath"], strap="The captain rests."),

    # --- finance / stewardship desk ----------------------------------------
    dict(file="og-finance.jpg", eyebrow="Biblical Stewardship &middot; Finance",
         headline=["Faithful with what", "God entrusted."],
         blurb="Money, assets, and opportunity handled with discipline &mdash; not fear, not greed.",
         desk="C5iSR &middot; Stewardship Desk", site="usmcmin.com"),
    dict(file="og-financial.jpg", eyebrow="Stewardship Desk &middot; Finance",
         headline=["C5iSR financial", "command."],
         blurb="Biblical stewardship tools for households who take provision seriously.",
         desk="C5iSR Stewardship Desk", site="usmcmin.com"),
    dict(file="og-finance-command.jpg", eyebrow="Command Center &middot; Ops",
         headline=["Family financial", "command."],
         blurb="Budgets, capital lanes, and provision tracking in one stewardship desk.",
         desk="C5iSR &middot; Stewardship Desk", site="usmcmin.com"),
    dict(file="og-finance-crypto.jpg", eyebrow="Digital Assets &middot; Crypto",
         headline=["Sound money.", "Sober judgment."],
         blurb="Crypto and digital assets through a Christ-centered stewardship lens.",
         desk="C5iSR &middot; Stewardship Desk", site="usmcmin.com"),
    dict(file="og-finance-investing.jpg", eyebrow="Faithful Investing &middot; Invest",
         headline=["Long horizon.", "Values aligned."],
         blurb="Stewardship over speculation &mdash; a written plan you keep when markets get loud.",
         desk="C5iSR Stewardship Desk", site="usmcmin.com"),
    dict(file="og-finance-resourcing.jpg", eyebrow="Kingdom Resourcing &middot; Give",
         headline=["Work hard.", "Give open-handed."],
         blurb="Multiple streams and diligent provision that advance the mission.",
         desk="C5iSR &middot; Stewardship Desk", site="usmcmin.com"),
    dict(file="og-finance-stewarding.jpg", eyebrow="Household Stewarding &middot; Home",
         headline=["Order in the", "home first."],
         blurb="Budgeting, debt freedom, and generosity &mdash; faithfulness starts at the "
               "kitchen table.",
         desk="C5iSR Stewardship Desk", site="usmcmin.com"),
    dict(file="og-finance-coaching.jpg", eyebrow="C5iSR COACHING &middot; COACH", eyebrow_asis=True,
         headline=["Christ-centered", "financial coaching."],
         blurb="Crypto, debt freedom, and family stewardship &mdash; without the casino mindset.",
         desk="C5iSR Stewardship Desk", site="usmcmin.com"),
    dict(file="og-finance-consulting.jpg", eyebrow="Book a Session",
         headline=["Walk away with", "a real plan."],
         blurb="Marine, minister, and operator. Free discovery call &mdash; then a clear next step.",
         desk="C5iSR Stewardship Desk", site="usmcmin.com"),
    dict(file="og-finance-intake.jpg", eyebrow="Coaching Intake",
         headline=["Your stewardship", "roadmap starts here."],
         blurb="Biblical financial coaching intake &mdash; C5iSR LLC with Adam Johns.",
         desk="C5iSR &middot; Stewardship Desk", site="usmcmin.com"),
    dict(file="og-finance-c5isr.jpg", eyebrow="C5iSR LLC &middot; AI", eyebrow_asis=True,
         headline=["You bring the problem.", "We bring the AI."],
         blurb="Agent-backed operating systems for owner-operated businesses &mdash; not "
               "chatbot demos.",
         desk="C5iSR LLC &middot; Consulting", site="usmcmin.com"),
    dict(file="og-finance-c5isr-crypto.jpg", eyebrow="C5iSR CRYPTO &middot; MARKETS", eyebrow_asis=True,
         headline=["Christ-centered crypto", "intelligence."],
         blurb="Market discipline through a biblical stewardship lens &mdash; never a "
               "get-rich promise.",
         desk="C5iSR Markets Desk", site="usmcmin.com"),

    # --- fitness / Coach Moop ----------------------------------------------
    dict(FIT, file="og-fitness.jpg", eyebrow="NASM &middot; fit20 &middot; Body Stewardship",
         headline=["Fitness with", "Coach Moop"],
         blurb="Strength, slow-rep training, and nutrition coaching rooted in biblical "
               "stewardship of the body."),
    dict(FIT, file="og-fitness-trainer.jpg", eyebrow="Meet Your Trainer",
         headline=["Coach Moop"],
         blurb="NASM CPT &middot; CNC &middot; PES &middot; WLS &middot; fit20. Marine veteran. "
               "Fredericksburg, VA."),
    dict(FIT, file="og-fitness-intake.jpg", eyebrow="Start Here &middot; Intake",
         headline=["Fitness Coaching", "Intake"],
         blurb="NASM-certified assessment: body comp, training history, nutrition, and a "
               "starter plan."),
    dict(FIT, file="og-fitness-supplements.jpg", eyebrow="MOOP&rsquo;s Real Stack",
         headline=["Supplement Stack"],
         blurb="What a Marine veteran trainer actually takes &mdash; and what he stopped "
               "wasting money on."),
    dict(FIT, file="og-fitness-supplement-detail.jpg", eyebrow="Supplement Detail &middot; Protocol",
         headline=["Protocol Notes"],
         blurb="Dose, timing, and why it stays in the stack &mdash; NASM-informed, field-tested."),
    dict(FIT, file="og-fitness-cert-cpt.jpg", eyebrow="Certification &middot; Coach Moop &middot; CPT",
         headline=["NASM Certified", "Personal Trainer"],
         blurb="Gold-standard personal training. NCCA-accredited OPT model programming."),
    dict(FIT, file="og-fitness-cert-cnc.jpg", eyebrow="Certification &middot; Coach Moop &middot; CNC",
         headline=["NASM Certified", "Nutrition Coach"],
         blurb="Evidence-based nutrition coaching for real habits and lasting results."),
    dict(FIT, file="og-fitness-cert-pes.jpg", eyebrow="Certification &middot; Coach Moop &middot; PES",
         headline=["NASM Performance", "Enhancement"],
         blurb="Athletic performance: speed, power, agility &mdash; specialist-level programming."),
    dict(FIT, file="og-fitness-cert-wls.jpg", eyebrow="Certification &middot; Coach Moop &middot; WLS",
         headline=["NASM Weight", "Loss Specialist"],
         blurb="Fat-loss science: hormones, behavior, and sustainable programming."),
    dict(FIT, file="og-fitness-cert-fit20.jpg", eyebrow="Certification &middot; Coach Moop &middot; fit20",
         headline=["fit20 Certified Trainer"],
         blurb="20 minutes, once a week. Slow-motion high-intensity strength training."),

    # --- shop and wellness --------------------------------------------------
    dict(file="og-shop.jpg", eyebrow="Ministry Shop",
         headline=["Wear the mission."],
         blurb="Faith-forward gear that supports Uniting, Serving, Mentoring, and Counseling "
               "Ministries work.",
         desk="Gear", ministry=False, site="usmcmin.com"),
    dict(file="og-melaleuca.jpg", eyebrow="Melaleuca Wellness",
         headline=["Better products.", "Better lives."],
         blurb="Safer home and wellness choices shipped direct &mdash; no inventory pressure.",
         desk="Preferred Member path", site="usmcmin.com"),

    # --- two legacy cards that advertise usmcmin.org, so they wear gold -----
    dict(file="og-fitness.png", headline=["Warrior Fitness Intake"],
         strap="Train the Temple &middot; NASM-Based Assessment",
         site="usmcmin.org", metal="gold", crest=GOLD_MARK),
    dict(file="og-financial.png", headline=["Financial Coaching"],
         strap="Christ-Centered Stewardship",
         site="usmcmin.org", metal="gold", crest=GOLD_MARK),
]


# RETIRED 2026-12-20 (Principal's ruling 2026-12-19): The Family Captain keeps its own navy and
# bronze, and the finance / C5iSR cards keep their own look. The black-and-silver definitions above
# for those cards were rejected. This script must never write them again: the live Family Captain
# cards were patched in place and the finance cards come from build-og-finance.py.
# og-financial.png (legacy gold card, used by no page) is left exactly as it is, by his word.
def is_retired(name: str) -> bool:
    return (name.startswith("og-fc-") or name.startswith("og-finance")
            or name in {"og-family-captain.png", "og-financial.jpg", "og-financial.png"})


def main() -> int:
    if not Path(CHROME).exists():
        print(f"Google Chrome not found at {CHROME}", file=sys.stderr)
        return 2
    OUT.mkdir(parents=True, exist_ok=True)
    only = set(sys.argv[1:])
    with tempfile.TemporaryDirectory() as td:
        tmpdir = Path(td)
        for card in CARDS:
            if only and card["file"] not in only:
                continue
            if is_retired(card["file"]):
                print(f"assets/og/{card['file']} — SKIPPED: retired from this script (see RETIRED note)")
                continue
            png = render(card, tmpdir)
            dest = OUT / card["file"]
            save(png, dest)
            print(f"assets/og/{card['file']} — {dest.stat().st_size:,} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
