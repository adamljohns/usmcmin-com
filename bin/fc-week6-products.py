#!/usr/bin/env -S /Users/moop_bot_pro/Scripts/python-automation
"""Week 6 printable products (blank, course brand): Tithe-First Budget sheet (front+back),
Storehouse Sweep, State of the House. Spec: Desk E input 2026-11-28. Usage: bin/fc-week6-products.py [--check]"""
import re, subprocess, sys, tempfile, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "downloads/family-captain/Family_Captain_Task_PDFs"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CSS = """
@page{size:Letter;margin:0.5in}
body{font-family:Georgia,'Times New Roman',serif;color:#1b2430;font-size:10pt;line-height:1.35;margin:0;background:#fff}
.k{font-family:Helvetica,Arial,sans-serif;font-size:8.5pt;letter-spacing:2.5px;text-transform:uppercase;color:#8B5A1F;font-weight:700}
h1{font-size:20pt;margin:.1em 0 .1em;color:#0f2a44;line-height:1.15}
.sub{font-style:italic;color:#3a4654;margin:0 0 .7em}
table{width:100%;border-collapse:collapse;margin:.4em 0}
th{font-family:Helvetica,Arial,sans-serif;font-size:8pt;letter-spacing:1.5px;text-transform:uppercase;color:#6b4e16;text-align:left;border-bottom:1.5px solid #c9b48a;padding:4px 6px}
td{border-bottom:1px solid #d9d2c3;padding:7px 6px;height:1.6em;vertical-align:top}
td.lab{width:34%;color:#1b2430}
td.sm{font-size:8.5pt;color:#5a6672;font-style:italic}
.row3{display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px;margin:.3em 0 .6em}
.blank{border-bottom:1px solid #6b7580;padding:2px 4px;min-height:1.5em}
.blank .k{display:block;font-size:7.5pt;letter-spacing:1.5px;margin-bottom:2px}
.note{font-size:9pt;color:#3a4654;margin:.5em 0}
.sig{display:grid;grid-template-columns:1fr 1fr 1fr;gap:20px;margin-top:1.1em}
.bars{display:flex;gap:18px;align-items:flex-end;height:70px;margin:.5em 0 .2em}
.bar{width:60px;border:1px solid #6b7580;height:100%;position:relative}
.bar.gold{border-color:#b08a2e;border-style:dashed}
.barlab{font-family:Helvetica,Arial,sans-serif;font-size:7.5pt;text-align:center;width:60px;margin-top:3px;color:#3a4654}
.box{border:1.5px solid #8B5A1F;padding:8px 12px;margin-top:.8em;border-radius:3px}
.chk{display:inline-block;width:.85em;height:.85em;border:1px solid #6b7580;vertical-align:-1px;margin-right:.35em}
.foot{position:fixed;bottom:0;left:0;right:0;font-family:Helvetica,Arial,sans-serif;font-size:7.5pt;color:#6b7580;display:flex;justify-content:space-between;border-top:1px solid #e0dccf;padding-top:4px}
.ex td{height:1.3em;padding:4px 6px}
.pb{page-break-before:always}
.vals div{border-bottom:1px solid #bfc7d0;height:1.5em}
"""
FOOT = '<div class="foot"><span>The Family Captain AI Boot Camp · Week 6 · Finance</span><span>{r}</span></div>'

def budget():
    debt = "".join(f'<tr><td class="lab"><span class="chk"></span><span class="sm">name it</span></td><td></td><td></td><td></td><td class="sm">household</td></tr>' for _ in range(3))
    fixed = "".join('<tr><td class="lab"></td><td></td><td></td><td></td><td class="sm">household / business</td></tr>' for _ in range(4))
    front = f"""<div class="k">Week 6 · Product 1</div><h1>Tithe-First Budget</h1><p class="sub">Last month, counted once. Giving is line one.</p>
<div class="row3"><div class="blank"><span class="k">Month</span>&nbsp;</div><div class="blank"><span class="k">Gross that posted</span>&nbsp;</div><div class="blank"><span class="k">A tenth of that gross</span>&nbsp;</div></div>
<table><tr><th style="width:34%">Line</th><th>What posted</th><th>Target</th><th>Gap</th><th>Household or business</th></tr>
<tr><td class="lab">1. Kingdom giving</td><td></td><td class="sm">the tenth you just wrote</td><td></td><td class="sm">household</td></tr>
<tr><td class="lab">2. Tax set-aside + savings</td><td></td><td class="sm">a tenth if you can; one percent is still a line</td><td></td><td class="sm">household</td></tr>
<tr><td class="lab" colspan="5" style="border-bottom:0;padding-bottom:0">3. Debt &mdash; one row per balance. <span class="sm">Tick the one we kill.</span></td></tr>{debt}
<tr><td class="lab" colspan="5" style="border-bottom:0;padding-bottom:0">4. Fixed costs <span class="sm">&mdash; mark each one</span></td></tr>{fixed}
<tr><td class="lab">5. Discretionary <span class="sm">&mdash; last, not first</span></td><td></td><td></td><td></td><td class="sm">household</td></tr></table>
<p class="note">Rows I have not reviewed yet: ________ . Card payments and transfers between my own accounts are not in these lines.</p>
<div class="k" style="margin-top:.6em">Giving &mdash; shade what you can show</div>
<div class="bars"><div class="bar"></div><div class="bar gold"></div><div class="bar"></div></div>
<div style="display:flex;gap:18px"><div class="barlab">Seen giving</div><div class="barlab">Claimed, not seen</div><div class="barlab">The tenth</div></div>
<p class="note">Do not add the dashed bar to the seen total.</p>
<p class="note" style="margin-top:1em"><em>She signs what she has seen.</em></p>
<div class="sig"><div class="blank"><span class="k">Captain</span>&nbsp;</div><div class="blank"><span class="k">Wife</span>&nbsp;</div><div class="blank"><span class="k">Date</span>&nbsp;</div></div>
{FOOT.format(r="Tithe-First Budget · front")}"""
    back = f"""<div class="pb"></div><div class="k">A worked example. Not your house.</div><h1 style="font-size:16pt">How the page reads when it is filled in</h1>
<p class="sub">Round teaching numbers. The lesson is the order, and what is not added together.</p>
<table class="ex"><tr><th style="width:34%">Line</th><th>What posted</th><th>Target</th><th>Gap</th><th>Household or business</th></tr>
<tr><td class="lab">Gross that posted</td><td>10,000</td><td></td><td></td><td class="sm">one stream did not post &mdash; not counted</td></tr>
<tr><td class="lab">1. Kingdom giving</td><td>200 seen</td><td>1,000</td><td>800</td><td class="sm">800 &ldquo;claimed&rdquo; did not post &mdash; dashed bar, not added</td></tr>
<tr><td class="lab">2. Tax set-aside + savings</td><td>1,200</td><td>1,300</td><td>100</td><td class="sm">household</td></tr>
<tr><td class="lab">3. Debt &mdash; Card A <span class="chk"></span> kill first</td><td>150 min</td><td>150 + extra</td><td></td><td class="sm">household</td></tr>
<tr><td class="lab">3. Debt &mdash; Card B</td><td>90 min</td><td>90</td><td></td><td class="sm">household</td></tr>
<tr><td class="lab">4. Mortgage</td><td>2,400</td><td>2,400</td><td></td><td class="sm">household</td></tr>
<tr><td class="lab">4. Rental cleaning + supplies</td><td>900</td><td>900</td><td></td><td class="sm"><b>business</b> &mdash; she does not sign this as groceries</td></tr>
<tr><td class="lab">4. Groceries, fuel, utilities</td><td>2,300</td><td>2,300</td><td></td><td class="sm">household</td></tr>
<tr><td class="lab">5. Discretionary</td><td>2,760</td><td>1,860</td><td>&minus;900</td><td class="sm">this is the line that shrinks so line 1 holds</td></tr></table>
<p class="note">What the example teaches: the 800 the family <em>meant</em> to give is drawn beside the 200 it can show, never added to it. The rental&rsquo;s costs sit on the page but are marked business, so the household total is honest. The gap on line 1 is paid for below line 1, not by line 1.</p>
<div class="k" style="margin-top:1em">Our adjustments</div><div class="vals"><div></div><div></div><div></div></div>
{FOOT.format(r="Tithe-First Budget · back")}"""
    return front + back

def sweep():
    rows = "".join('<tr><td></td><td></td><td class="sm">month / year</td><td class="sm">Serves &nbsp;·&nbsp; Tolerated &nbsp;·&nbsp; Gone</td><td class="sm">line one · the debt · leave it</td></tr>' for _ in range(8))
    return f"""<div class="k">Week 6 · Product 2</div><h1>Storehouse Sweep</h1><p class="sub">Every recurring charge. One verdict. One dollar moved tonight.</p>
<div class="k">Our Family Values</div><p class="note" style="margin:.1em 0 .2em">If Week 1 was skipped, write three to five declarative lines now, before the list.</p>
<div class="vals"><div></div><div></div><div></div><div></div><div></div></div>
<table style="margin-top:.8em"><tr><th>Charge (name only)</th><th>Amount</th><th>How often</th><th>Verdict</th><th>New home of the dollar</th></tr>{rows}</table>
<p class="note">Look where subscriptions hide: the phone&rsquo;s subscription list, the app store, the online retailer, the payment app, and the charge that only hits once a year.</p>
<div class="box"><div class="k">Tonight</div>
<p class="note">The one marked Gone: ______________________ &nbsp;&nbsp; Confirmation saved: <span class="chk"></span> yes &nbsp; <span class="chk"></span> no</p>
<p class="note">The dollar now sits on: <span class="chk"></span> line one &nbsp; <span class="chk"></span> the debt we named</p></div>
<p class="note" style="margin-top:.8em"><em>Tolerated is a season. Write the month it expires next to it.</em></p>
{FOOT.format(r="Storehouse Sweep · print me")}"""

def house():
    def bars(labels):
        return '<div class="bars">' + "".join('<div class="bar%s"></div>' % (" gold" if "Claimed" in l else "") for l in labels) + '</div><div style="display:flex;gap:18px">' + "".join(f'<div class="barlab">{l}</div>' for l in labels) + "</div>"
    jobs = "".join(f'<tr><td class="lab">{w}</td><td></td></tr>' for w in ("Captain", "Wife", "", "", ""))
    return f"""<div class="k">Week 6 · Product 3</div><h1>The State of the House</h1><p class="sub">Shares, not dollars. A child may hear this page.</p>
<div class="k">1 · Giving</div>{bars(["Seen","Claimed, not on the books","The mark: ten cents of each dollar"])}
<p class="note">We will count only what we can show. This month that means ______________________________.</p>
<div class="k" style="margin-top:.7em">2 · Where the month came from</div>{bars(["________","________","________","________"])}
<p class="note">One stream we expected did not post. It is ______________. We will not pretend it arrived.</p>
<div class="k" style="margin-top:.7em">3 · The debt</div>
<p class="note">The house note stays. The one we kill first is ______________. <span class="sm">No balances, no rates. The name is enough for the room; the index card with the numbers stays between husband and wife.</span></p>
<table style="margin-top:.6em"><tr><th style="width:34%">Who</th><th>The job this month</th></tr>{jobs}</table>
<p class="note">A child&rsquo;s job is concrete and small. The youngest does not carry a number.</p>
<div class="k" style="margin-top:.7em">Three decisions, out loud</div>
<p class="note">Giving first, and only what we can show? &nbsp; <span class="chk"></span> yes &nbsp; <span class="chk"></span> not yet<br>
The one debt, until it is gone? &nbsp; <span class="chk"></span> yes &nbsp; <span class="chk"></span> not yet<br>
The one subscription that dies before we meet again? &nbsp; <span class="chk"></span> yes &nbsp; <span class="chk"></span> not yet</p>
<p class="note" style="margin-top:1em"><em>If a number would embarrass a child at school, it does not go on this page.</em></p>
{FOOT.format(r="State of the House · read aloud")}"""

def render(body, name, check):
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
        f.write(f"<!doctype html><meta charset='utf-8'><style>{CSS}</style><body>{body}</body>"); src = f.name
    target = (Path(tempfile.gettempdir()) if check else OUT) / name
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--hide-scrollbars", f"--print-to-pdf={target}", f"file://{src}"], check=True, capture_output=True, timeout=90)
    os.unlink(src)
    n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(target)], capture_output=True, text=True).stdout).group(1))
    print(f"{'check' if check else 'wrote'} {name} pages={n}")
    return n

if __name__ == "__main__":
    check = "--check" in sys.argv
    r = [render(budget(), "W6_P1_Tithe-First_Budget_Sheet.pdf", check) == 2,
         render(sweep(), "W6_P2_Storehouse_Sweep.pdf", check) == 1,
         render(house(), "W6_P3_State_of_the_House.pdf", check) == 1]
    sys.exit(0 if all(r) else 1)
