#!/usr/bin/env -S /Users/moop_bot_pro/Scripts/python-automation
"""Regenerate Family Captain task sheets + Week Runner PDFs from the week pages.

Source of truth is family-captain-week-N.html. Output paths are read from each
task-block's own "Open task PDF" href, so the page and its PDFs cannot drift.
Light-ink print design (white paper, thin rules). Also refreshes
Family_Captain_Task_PDFs.zip so the bundle never falls behind. Usage:
    bin/fc-task-pdfs.py [--weeks 6] [--check]   # --check: render only, print page counts
"""
import argparse, html, os, re, subprocess, sys, tempfile, zipfile
from datetime import date
from pathlib import Path
try:
    from bs4 import BeautifulSoup
except ImportError:
    sys.exit("bs4 required: pip3 install beautifulsoup4")

ROOT = Path(__file__).resolve().parents[1]
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CSS = """
@page{size:Letter;margin:0.55in}
*{box-sizing:border-box}
body{font-family:Georgia,'Times New Roman',serif;color:#1b2430;font-size:10.5pt;line-height:1.4;margin:0;background:#fff}
.kicker{font-family:Helvetica,Arial,sans-serif;font-size:8.5pt;letter-spacing:2.5px;text-transform:uppercase;color:#8B5A1F;font-weight:700}
h1{font-size:21pt;margin:.1em 0 .15em;color:#0f2a44;line-height:1.15}
h2{font-size:13pt;margin:1em 0 .3em;color:#0f2a44;border-bottom:1px solid #c9b48a;padding-bottom:3px}
.tag{font-style:italic;color:#3a4654;margin:0 0 .6em}
.rule{border:0;border-top:1px solid #c9b48a;margin:.6em 0}
p{margin:0 0 .5em}
ul{margin:.2em 0 .5em 1.1em;padding:0}
li{margin:.15em 0}
li.sub{list-style:circle;margin-left:1em}
.label{font-family:Helvetica,Arial,sans-serif;font-size:8pt;letter-spacing:2px;text-transform:uppercase;color:#6b4e16;margin-top:.7em}
.callout{border-left:3px solid #8B5A1F;padding:.3em .7em;margin:.6em 0;color:#2a3440}
.scrip{font-style:italic;color:#2a3440;margin:.5em 0}
.lines{margin-top:.6em}
.lines div{border-bottom:1px solid #bfc7d0;height:1.45em}
.grid{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px}
.card{border:1px solid #d9d2c3;padding:8px 10px;border-radius:4px;font-size:9.4pt}
.card h3{margin:0 0 .2em;font-size:10.5pt;color:#0f2a44}
.drills{columns:2;column-gap:18px;font-size:9.2pt}
.drills div{break-inside:avoid;margin:.15em 0}
.drills b{color:#8B5A1F;font-family:Helvetica,Arial,sans-serif;font-size:8.5pt}
.foot{position:fixed;bottom:0;left:0;right:0;font-family:Helvetica,Arial,sans-serif;font-size:7.5pt;color:#6b7580;display:flex;justify-content:space-between;border-top:1px solid #e0dccf;padding-top:4px}
.never{font-size:9.2pt;margin:.3em 0 .7em}
.never ol{margin:.2em 0 .2em 1.3em;padding:0}
.never li{margin:.05em 0}
.chk{display:inline-block;width:.85em;height:.85em;border:1px solid #6b7580;vertical-align:-1px;margin-right:.4em}
"""

def text(el):
    return html.unescape(el.get_text(" ", strip=True)) if el else ""

NEVER_LINK = re.compile(r'<a [^>]*#never[^>]*>(.*?)</a>([.,]?)', re.S)  # a link is no use on paper, so quote it

def li_html(ul):
    out = []
    for li in ul.find_all("li", recursive=False):
        inner = "".join(str(c) for c in li.children if getattr(c, "name", None) != "ul")
        inner = NEVER_LINK.sub(r"“\1\2”", inner)
        inner = re.sub(r"<[^>]+>", "", inner).strip()
        out.append(f'<li><span class="chk"></span>{inner}')
        sub = li.find("ul")
        if sub:
            out.append("<ul>" + "".join(f'<li class="sub">{text(s)}</li>' for s in sub.find_all("li")) + "</ul>")
        out.append("</li>")
    return "<ul>" + "".join(out) + "</ul>"

def callouts(blk):
    """The task's first callout, plus the house rules when the task has them."""
    all_ = [(text(co.find(class_="callout-label")), re.sub(r"</?a\b[^>]*>", "", co.find(class_="callout-body").decode_contents()))
            for co in blk.find_all(class_="callout")]
    rules = [c for c in all_ if c[0].upper().startswith("HOUSE RULES")]
    return rules + [c for c in all_ if c not in rules][:1]

def parse_week(n):
    soup = BeautifulSoup((ROOT / f"family-captain-week-{n}.html").read_text(), "html.parser")
    hero = soup.find("header", class_="week-hero")
    week = dict(
        n=n, title=text(hero.find("h1")), tag=text(hero.find(class_="week-tag")),
        scrip=text(hero.find(class_="week-scrip")).replace("📖", "").replace("↗", "").strip(),
        sail=text(hero.find(class_="sail-chip")).replace("SAIL OF THE WEEK", "").strip(),
        tasks=[], drills=[], runner=None, never=[],
    )
    nv = soup.find("article", id="never")  # the safety list (Week 1) goes on the runner
    if nv and nv.find("ol"): week["never"] = [text(li) for li in nv.find("ol").find_all("li")]
    rl = soup.find(class_="runner-link")
    if rl and rl.get("href"): week["runner"] = rl["href"]
    for blk in soup.find_all("article", class_="task-block"):
        link = blk.find(class_="task-pdf-link")
        if not link or not link.get("href"): continue
        week["tasks"].append(dict(
            kicker=text(blk.find(class_="task-kicker")), title=text(blk.find(class_="task-title")),
            tag=text(blk.find(class_="task-tagline")), setup=text(blk.find(class_="task-setup")),
            actions=li_html(blk.find("ul", class_="task-actions")) if blk.find("ul", class_="task-actions") else "",
            callouts=callouts(blk),
            scrip=text(blk.find(class_="task-scripture")).replace("SCRIPTURE SIT", "").strip(),
            out=link["href"],
        ))
    for d in soup.find_all("li", class_="drill-item"):
        week["drills"].append((text(d.find(class_="drill-day")), text(d.find(class_="drill-text"))))
    return week

FOOT = '<div class="foot"><span>The Family Captain AI Boot Camp · SACA — Self-Assigned Captain\'s Action · Revised ' + f"{date.today():%b} {date.today().day}, {date.today().year}" + '</span><span>{right}</span></div>'

def task_html(w, t):
    co = "".join(f'<div class="callout"><div class="label" style="margin-top:0">{a}</div>{b}</div>' for a, b in t["callouts"])
    return f"""<!doctype html><meta charset="utf-8"><style>{CSS}</style><body>
<div class="kicker">{t['kicker']}</div><h1>{t['title']}</h1><p class="tag">{t['tag']}</p>
<p>{t['setup']}</p><div class="label">Action checklist</div>{t['actions']}{co}
<div class="label">Scripture sit</div><p class="scrip">{t['scrip']}</p>
<div class="label">What I noticed</div><div class="lines"><div></div><div></div><div></div></div>
<div class="label">Captain's next move</div><div class="lines"><div></div><div></div></div>
{FOOT.format(right="Captain's SACA sheet · usmcmin.com/family-captain")}</body>"""

def runner_html(w):
    def top_only(actions):  # runner cards carry the checklist, not the sub-bullets (those live on the task sheet)
        # Match only a list that STARTS with a sub-bullet. A looser pattern once deleted every step before it.
        out = re.sub(r'<ul><li class="sub">.*?</ul>', "", actions, flags=re.S)
        out = re.sub(r'(<li><span class="chk"></span>[^<]*:)\s*</li>', r"\1 <i>(steps on the task sheet)</i></li>", out)
        return out.replace("house rules below", "house rules on the task sheet")
    cards = "".join(
        f'<div class="card"><div class="kicker">SACA {i}</div><h3>{t["title"]}</h3><p class="tag" style="margin:0 0 .3em;font-size:8.8pt">{t["tag"]}</p>{top_only(t["actions"])}</div>'
        for i, t in enumerate(w["tasks"], 1))
    never = ('<div class="callout never"><div class="label" style="margin-top:0">Before SACA 1: what never goes in</div><ol>'
             + "".join(f"<li>{x}</li>" for x in w["never"])
             + "</ol><i>Write these on a card. Turn off training in each AI tool too (the steps are on the Week 1 page).</i></div>") if w["never"] else ""
    # long weeks get smaller type so the runner stays one page
    size = len(re.sub(r"<[^>]+>", "", cards)) + (700 if w["never"] else 0)
    fit = ""
    if size > 3000:
        fit = ".grid{gap:8px}.grid .card{padding:6px 8px}.grid .card ul{font-size:7.9pt;line-height:1.24}.drills{font-size:8pt;line-height:1.3}h2{margin:.6em 0 .25em}"
    elif size > 2000:
        fit = ".grid .card ul{font-size:8.3pt;line-height:1.27}.drills{font-size:8.5pt}h2{margin:.7em 0 .25em}"
    drills = "".join(f"<div><b>{d}</b> {x}</div>" for d, x in w["drills"])
    return f"""<!doctype html><meta charset="utf-8"><style>{CSS}
.grid .card ul{{margin-left:.9em;font-size:8.4pt;line-height:1.3}} .grid .card li{{margin:.08em 0}} .drills{{font-size:8.6pt}} {fit}</style><body>
<div class="kicker">The Captain's Week Runner</div>
<h1 style="font-size:17pt">Week {w['n']} · {w['title']}</h1><p class="tag" style="margin:0 0 .3em">{w['tag']}</p>
<p class="tag">Sail of the week: {w['sail']} · {w['scrip']} · Rule: <b>any one SACA completes the week</b> — do all three to go deeper.</p>
{never}<div class="grid">{cards}</div>
<h2>This week's Captain's Drills — 90 seconds each</h2><div class="drills">{drills}</div>
<p style="margin-top:.8em"><span class="chk"></span>Mark the Chart: Week {w['n']} complete — which SACA? ____________________</p>
{FOOT.format(right=f"Week {w['n']} Runner · print me")}</body>"""

def render(html_str, out_path, check):
    out_path = ROOT / out_path
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
        f.write(html_str); src = f.name
    target = out_path if not check else Path(tempfile.gettempdir()) / out_path.name
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--hide-scrollbars",
                    f"--print-to-pdf={target}", f"file://{src}"], check=True, capture_output=True, timeout=90)
    os.unlink(src)
    pages = subprocess.run(["pdfinfo", str(target)], capture_output=True, text=True).stdout
    n = re.search(r"Pages:\s+(\d+)", pages); n = int(n.group(1)) if n else -1
    flag = "" if n == 1 else "  <-- NOT ONE PAGE"
    print(f"{'check ' if check else 'wrote '}{out_path.relative_to(ROOT)}  pages={n}{flag}")
    return n

def refresh_zip():
    folder = ROOT / "downloads/family-captain/Family_Captain_Task_PDFs"
    with zipfile.ZipFile(folder.with_suffix(".zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(folder.glob("*.pdf")): z.write(f, f.name)
    print(f"wrote {folder.with_suffix('.zip').relative_to(ROOT)}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--weeks", default="1,2,3,4,5,6,7"); ap.add_argument("--check", action="store_true")
    a = ap.parse_args(); bad = 0
    for n in [int(x) for x in a.weeks.split(",")]:
        w = parse_week(n)
        for t in w["tasks"]:
            bad += render(task_html(w, t), t["out"], a.check) != 1
        if w["runner"]:
            bad += render(runner_html(w), w["runner"], a.check) != 1
    if not a.check: refresh_zip()
    sys.exit(1 if bad else 0)
