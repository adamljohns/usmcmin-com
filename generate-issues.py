#!/usr/bin/env python3
"""Generate individual issue detail pages from issues.json"""
import html
import json
import os

def _esc(s):
    return html.escape(str(s or ''), quote=True)

def _json_ld(issue, page_url):
    data = {
        '@context': 'https://schema.org',
        '@type': 'NewsArticle',
        'headline': issue['title'],
        'description': issue.get('summary', ''),
        'url': page_url,
        'inLanguage': 'en-US',
        'author': {
            '@type': 'Organization',
            'name': 'Uniting, Serving, Mentoring, and Counseling Ministries',
            'url': 'https://usmcmin.com',
        },
        'publisher': {
            '@type': 'Organization',
            'name': 'Uniting, Serving, Mentoring, and Counseling Ministries',
            'url': 'https://usmcmin.com',
            'logo': {
                '@type': 'ImageObject',
                'url': 'https://usmcmin.com/assets/img/crest-2026.png',
            },
        },
        'isPartOf': {
            '@type': 'WebPage',
            'name': 'RESOLUTE Citizen Issues',
            'url': 'https://usmcmin.com/citizen-issues.html',
        },
    }
    if issue.get('date'):
        data['datePublished'] = issue['date']
    return json.dumps(data, ensure_ascii=False)

def generate_issue_page(issue):
    slug = issue['slug']
    page_url = f'https://usmcmin.com/issues/{slug}.html'
    title = issue['title']
    summary = issue.get('summary', '')
    og_rel = f'assets/og/issues/{slug}-og.jpg'
    og_path = os.path.join(os.path.dirname(__file__), og_rel)
    og_image = f'https://usmcmin.com/{og_rel}' if os.path.isfile(og_path) else 'https://usmcmin.com/assets/og/og-citizen.jpg'
    urgency_class = {'critical': 'urgency-critical', 'soon': 'urgency-soon', 'info': 'urgency-info'}.get(issue.get('urgency', 'info'), 'urgency-info')
    card_class = {'critical': 'issue-card-urgent', 'soon': 'issue-card-upcoming', 'info': 'issue-card-info'}.get(issue.get('urgency', 'info'), 'issue-card-info')

    supporters_html = ''
    if issue.get('supporters'):
        supporters_html = '<h3>Who Supports This</h3><ul>'
        for s in issue['supporters']:
            supporters_html += f'<li>{s}</li>'
        supporters_html += '</ul>'

    opponents_html = ''
    if issue.get('opponents'):
        opponents_html = '<h3>Who Opposes This</h3><ul>'
        for o in issue['opponents']:
            opponents_html += f'<li>{o}</li>'
        opponents_html += '</ul>'

    result_html = ''
    r = issue.get('result')
    if r:
        status_txt = {
            'passed': 'Passed',
            'defeated': 'Defeated',
            'passed-enjoined': 'Passed — certification blocked in court',
            'pending': 'Pending',
        }.get(r.get('status', ''), r.get('outcome') or str(r.get('status', '')).replace('-', ' ').title())
        tally = ''
        if r.get('yes_pct') is not None and r.get('no_pct') is not None:
            tally = f" &middot; {r['yes_pct']}% Yes / {r['no_pct']}% No"
        decided = f" &middot; decided {r['decided_date']}" if r.get('decided_date') else ''
        note_html = ''
        if r.get('note'):
            note_html = f'<div style="margin-top:6px;color:var(--gray);font-size:0.85rem;line-height:1.6;">{r["note"]}</div>'
        src = r.get('source') or {}
        src_html = ''
        if src.get('url'):
            label = src.get('label', src['url'])
            src_html = f'<div style="margin-top:8px;font-size:0.8rem;color:var(--gray);">Result source: <a href="{src["url"]}" target="_blank" rel="noopener" style="color:#8B5A1F;font-weight:600;text-decoration:none;">{label}</a></div>'
        result_html = (
            '\n    <div style="margin:0 0 18px;padding:14px 18px;background:rgba(201,168,76,0.06);'
            'border:1px solid rgba(201,168,76,0.25);border-left:4px solid #c9a84c;border-radius:8px;">'
            '<span style="display:inline-block;font-size:0.7rem;font-weight:700;text-transform:uppercase;'
            'letter-spacing:1px;color:#8B5A1F;">Official Result</span>'
            f'<div style="color:var(--white);font-size:0.95rem;font-weight:700;margin-top:4px;">{status_txt}{tally}{decided}</div>'
            f'{note_html}{src_html}</div>'
        )

    sources_html = ''
    if issue.get('sources'):
        sources_html = '<div class="issue-sources"><h3>Sources &amp; Resources</h3>'
        for src in issue['sources']:
            label = src.get('label', src.get('url', ''))
            url = src.get('url', '#')
            sources_html += f'<a href="{url}" target="_blank" rel="noopener">{label}</a>'
        sources_html += '</div>'

    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="canonical" href="{page_url}">
  <title>{_esc(title)} — RESOLUTE Citizen | Uniting, Serving, Mentoring, and Counseling Ministries</title>
  <meta name="description" content="{_esc(summary)}">
  <meta property="og:title" content="{_esc(title)} — RESOLUTE Citizen">
  <meta property="og:description" content="{_esc(summary)}">
  <meta property="og:url" content="{page_url}">
  <meta property="og:type" content="article">
  <meta property="og:site_name" content="RESOLUTE Citizen">
  <meta property="og:image" content="{og_image}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{_esc(title)}">
  <meta name="twitter:description" content="{_esc(summary)}">
  <meta name="twitter:image" content="{og_image}">
  <script type="application/ld+json">{_json_ld(issue, page_url)}</script>
  <link rel="stylesheet" href="../assets/css/main.min.css?v=1209n">
  <link rel="icon" type="image/svg+xml" href="../assets/icons/favicon.svg">
  <link rel="icon" type="image/png" sizes="32x32" href="../assets/icons/favicon-32.png">
  <link rel="apple-touch-icon" href="../assets/icons/apple-touch-icon.png">
  <script>(function(){{try{{var s=localStorage.getItem('usmc-theme')||localStorage.getItem('theme');if(s!=='light')document.documentElement.setAttribute('data-theme','dark');}}catch(e){{}}}})();</script>
  <style>
    .issue-container {{ max-width: 900px; margin: 0 auto; padding: var(--nav-clear) 20px 20px; }}
    .issue-back {{ display: inline-block; color: var(--accent); text-decoration: none; font-size: 0.85rem; margin-bottom: 20px; }}
    .issue-back:hover {{ text-decoration: underline; }}

    .issue-header {{
      padding: 32px 24px;
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      margin-bottom: 24px;
      border-left: 4px solid {'#f44336' if issue.get('urgency') == 'critical' else '#FFC107' if issue.get('urgency') == 'soon' else 'var(--accent)'};
    }}
    .issue-date {{
      font-size: 0.72rem;
      color: #c9a84c;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 1px;
      margin-bottom: 8px;
    }}
    .issue-urgency {{
      display: inline-block;
      font-size: 0.65rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 1px;
      padding: 2px 8px;
      border-radius: 4px;
      margin-left: 8px;
    }}
    .{urgency_class} {{ background: {'rgba(244,67,54,0.15); color: #f44336;' if issue.get('urgency') == 'critical' else 'rgba(255,193,7,0.15); color: #FFC107;' if issue.get('urgency') == 'soon' else 'rgba(107,114,128,0.15); color: #9ca3af;'} }}
    .issue-header h1 {{
      font-size: clamp(1.4rem, 3vw, 2rem);
      color: var(--white);
      margin-bottom: 6px;
      font-weight: 800;
    }}
    .issue-location {{ font-size: 0.88rem; color: var(--gray); }}

    .issue-body {{
      padding: 24px;
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      margin-bottom: 24px;
    }}
    .issue-body p {{ color: var(--gray); font-size: 0.92rem; line-height: 1.8; margin-bottom: 12px; }}
    .issue-body h3 {{ color: var(--white); font-size: 1.05rem; margin: 20px 0 10px; font-family: var(--font-main); }}
    .issue-body ul {{ margin-left: 20px; color: var(--gray); font-size: 0.9rem; line-height: 1.8; }}
    .issue-body ul li {{ margin-bottom: 6px; }}

    .issue-analysis {{
      padding: 24px;
      background: rgba(201,168,76,0.04);
      border: 1px solid rgba(201,168,76,0.15);
      border-radius: var(--radius);
      margin-bottom: 24px;
    }}
    .issue-analysis h2 {{ color: #c9a84c; font-size: 1rem; margin-bottom: 10px; text-transform: uppercase; letter-spacing: 1px; }}
    .issue-analysis p {{ color: var(--gray); font-size: 0.92rem; line-height: 1.8; }}
    .issue-analysis .scripture {{
      margin-top: 16px;
      font-style: italic;
      color: var(--gray);
      font-size: 0.9rem;
      padding-top: 12px;
      border-top: 1px solid rgba(201,168,76,0.15);
    }}
    .issue-analysis .scripture cite {{ color: #c9a84c; font-style: normal; font-weight: 600; font-size: 0.82rem; }}

    .issue-share {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 10px 12px;
      padding: 16px 20px;
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      margin-bottom: 24px;
    }}
    .issue-share-label {{
      font-size: 0.72rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 1px;
      color: #c9a84c;
      margin-right: 4px;
    }}
    .issue-share-actions {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      flex: 1;
    }}
    .issue-share-btn {{
      appearance: none;
      border: 1px solid rgba(201,168,76,0.35);
      background: rgba(201,168,76,0.06);
      color: var(--white);
      font-size: 0.82rem;
      font-weight: 600;
      padding: 8px 14px;
      border-radius: 6px;
      cursor: pointer;
      text-decoration: none;
      line-height: 1.2;
    }}
    .issue-share-btn:hover {{
      background: rgba(201,168,76,0.14);
      border-color: rgba(201,168,76,0.55);
    }}
    .issue-share-btn.copied {{
      background: rgba(74,222,128,0.18);
      border-color: rgba(74,222,128,0.45);
      color: #4ade80;
    }}
    .issue-share-native {{ display: none; }}
    @media (max-width: 640px) {{
      .issue-share-native.share-available {{ display: inline-block; }}
    }}

    .issue-sources {{
      padding: 20px 24px;
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      margin-bottom: 24px;
    }}
    .issue-sources h3 {{ color: var(--accent); font-size: 1rem; margin-bottom: 12px; }}
    .issue-sources a {{ color: var(--accent); text-decoration: none; font-size: 0.85rem; display: block; margin-bottom: 6px; }}
    .issue-sources a:hover {{ text-decoration: underline; }}

    footer {{ text-align: center; padding: 30px 20px; color: var(--gray); font-size: 0.82rem; border-top: 1px solid var(--border); margin-top: 40px; }}
    footer a {{ color: var(--accent); text-decoration: none; }}
  </style>
</head>
<body>

<nav>
  <a href="/" class="nav-brand" style="text-decoration:none">
    <img src="../assets/img/crest-2026.png" alt="Uniting, Serving, Mentoring, and Counseling Ministries" style="object-fit:contain">
    <div class="nav-brand-text">
      <div class="name name-full">Uniting, Serving, Mentoring, and Counseling Ministries</div>
      <div class="tag">Warriors Equipped</div>
    </div>
  </a>
  <ul class="nav-links">
    <li><a href="../mission.html">Mission</a></li>
    <li><a href="../shop.html">Shop</a></li>
    <li><a href="../coaching.html">Coaching</a></li>
    <li><a href="../about.html">About</a></li>
    <li><a href="https://usmcmin.org" target="_blank">Ministry Site</a></li>
  </ul>
  <a href="../coaching.html" class="btn nav-cta">Book a Session</a>
  <button class="theme-toggle" id="themeToggle" aria-label="Toggle theme">&#9789;</button>
  <button class="nav-toggle" aria-label="Menu"><span></span><span></span><span></span></button>
</nav>

<div class="issue-container">
  <a href="../citizen-issues.html" class="issue-back">&larr; Back to Issues</a>

  <div class="issue-header">
    <div class="issue-date">
      {issue.get('date', '')}
      <span class="issue-urgency {urgency_class}">{issue.get('urgency_label', '')}</span>
    </div>
    <h1>{issue['title']}</h1>
    <div class="issue-location">{issue.get('location', '')}</div>
  </div>

  <div class="issue-body">{result_html}
    {issue.get('body', '')}
    {supporters_html}
    {opponents_html}
  </div>

  <div class="issue-analysis">
    <h2>RESOLUTE Citizen Analysis</h2>
    <p>{issue.get('analysis', '')}</p>
    <div class="scripture">
      <p>"{issue.get('scripture', '')}"</p>
      <cite>&mdash; {issue.get('scripture_ref', '')}</cite>
    </div>
  </div>

  <div class="issue-share" data-share-title="{_esc(title)}" data-share-url="{page_url}">
    <span class="issue-share-label">Share</span>
    <div class="issue-share-actions">
      <button type="button" class="issue-share-btn" data-share="x">Share on X</button>
      <button type="button" class="issue-share-btn" data-share="facebook">Share on Facebook</button>
      <button type="button" class="issue-share-btn" data-share="copy">Copy link</button>
      <button type="button" class="issue-share-btn issue-share-native" data-share="native">Share…</button>
    </div>
  </div>

  {sources_html}
</div>

<footer>
  <p><strong>RESOLUTE Citizen</strong> &mdash; a module of <a href="https://usmcmin.org">Uniting, Serving, Mentoring, and Counseling Ministries</a></p>
  <p style="margin-top:6px;font-size:0.72rem;"><a href="../citizen-issues.html">All Issues</a> | <a href="../citizen.html">Candidate Scorecard</a> | <a href="../sitemap.html">Sitemap</a></p>
</footer>

<script>
(function() {{
  var navToggle = document.querySelector('.nav-toggle');
  var navLinks = document.querySelector('.nav-links');
  if (navToggle && navLinks) {{
    navToggle.addEventListener('click', function() {{ navLinks.classList.toggle('open'); }});
  }}
}})();
</script>
<script>
(function() {{
  var row = document.querySelector('.issue-share');
  if (!row) return;
  var shareTitle = row.getAttribute('data-share-title') || document.title;
  var shareUrl = row.getAttribute('data-share-url') || window.location.href.split('#')[0];
  var nativeBtn = row.querySelector('[data-share="native"]');
  if (nativeBtn && navigator.share) {{
    nativeBtn.classList.add('share-available');
  }}
  row.addEventListener('click', function(e) {{
    var btn = e.target.closest('.issue-share-btn');
    if (!btn) return;
    var kind = btn.getAttribute('data-share');
    var tweetText = shareTitle + ' — RESOLUTE Citizen';
    if (kind === 'x') {{
      window.open(
        'https://twitter.com/intent/tweet?text=' + encodeURIComponent(tweetText) + '&url=' + encodeURIComponent(shareUrl),
        '_blank', 'noopener'
      );
    }} else if (kind === 'facebook') {{
      window.open(
        'https://www.facebook.com/sharer/sharer.php?u=' + encodeURIComponent(shareUrl),
        '_blank', 'noopener'
      );
    }} else if (kind === 'native' && navigator.share) {{
      navigator.share({{ title: shareTitle, text: tweetText, url: shareUrl }}).catch(function() {{}});
    }} else if (kind === 'copy') {{
      var done = function() {{
        btn.classList.add('copied');
        var prev = btn.textContent;
        btn.textContent = 'Copied!';
        setTimeout(function() {{
          btn.classList.remove('copied');
          btn.textContent = prev;
        }}, 1500);
      }};
      if (navigator.clipboard && navigator.clipboard.writeText) {{
        navigator.clipboard.writeText(shareUrl).then(done);
      }} else {{
        var ta = document.createElement('textarea');
        ta.value = shareUrl;
        document.body.appendChild(ta);
        ta.select();
        try {{ document.execCommand('copy'); done(); }} catch (err) {{}}
        document.body.removeChild(ta);
      }}
    }}
  }});
}})();
</script>
<script>
(function() {{
  var toggle = document.getElementById('themeToggle');
  var saved = localStorage.getItem('usmc-theme');
  if (saved !== 'light') {{
    document.documentElement.setAttribute('data-theme', 'dark');
    toggle.textContent = '\\u2600\\uFE0F';
  }}
  toggle.addEventListener('click', function() {{
    var isDark = document.documentElement.getAttribute('data-theme') === 'dark';
    if (isDark) {{
      document.documentElement.removeAttribute('data-theme');
      localStorage.setItem('usmc-theme', 'light');
      toggle.textContent = '\\uD83C\\uDF19';
    }} else {{
      document.documentElement.setAttribute('data-theme', 'dark');
      localStorage.setItem('usmc-theme', 'dark');
      toggle.textContent = '\\u2600\\uFE0F';
    }}
  }});
}})();
</script>
<script data-goatcounter="https://usmcmin.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
</body>
</html>'''

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_path = os.path.join(base_dir, 'data', 'issues.json')
    issues_dir = os.path.join(base_dir, 'issues')
    os.makedirs(issues_dir, exist_ok=True)

    with open(data_path, 'r') as f:
        data = json.load(f)

    count = 0
    for issue in data['issues']:
        slug = issue.get('slug', '')
        if not slug:
            continue
        html = generate_issue_page(issue)
        filepath = os.path.join(issues_dir, f'{slug}.html')
        with open(filepath, 'w') as f:
            f.write(html)
        count += 1

    print(f'Generated {count} issue detail pages in {issues_dir}/')

if __name__ == '__main__':
    main()
