"""dirbar.py — the one source for the "Directories" bar (2026-12-05).

Used by generate-profiles.py, the business-directory generators
(fxbg/commerce/scripts/render-profile.py, build-categories.py) and
add-directories-bar.py (hand-written pages). Styles: assets/css/directories.css.
Search: assets/js/directories.js.

Bump ASSET_V whenever directories.css or directories.js change: the Worker
serves .css/.js with a one-year immutable cache.
"""

ASSET_V = "1205d"

HEAD_TAGS = (
    f'<link rel="stylesheet" href="/assets/css/directories.css?v={ASSET_V}">'
    f'<script src="/assets/js/directories.js?v={ASSET_V}" defer></script>'
)

_SEARCH_ICON = (
    '<svg viewBox="0 0 20 20" aria-hidden="true" focusable="false"><circle cx="8.5" cy="8.5" r="6" '
    'fill="none" stroke="currentColor" stroke-width="2"/><path d="M13 13l5 5" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round"/></svg>'
)

ITEMS = [
    # key, label, href, extra class
    ("officials", "Officials", "/citizen.html", ""),
    ("reps", "Find my reps", "/find-my-reps.html", " dirbar-wide"),
    ("businesses", "Businesses", "/fxbg/commerce/", ""),
    ("churches", "Churches", "https://usmcmin.org/churches.html", ""),
    ("wire", "Wire", "/wire.html", ""),
]

MARK_START = "<!-- dirbar:start -->"
MARK_END = "<!-- dirbar:end -->"


def render(active: str = "", flow: bool = False) -> str:
    """Return the bar HTML. active = one of the ITEMS keys; flow=True for pages
    without the fixed ministry masthead (business directory)."""
    links = []
    for key, label, href, cls in ITEMS:
        on = " is-on" if key == active else ""
        cur = ' aria-current="page"' if key == active else ""
        links.append(f'<a class="dirbar-link{cls}{on}" href="{href}"{cur}>{label}</a>')
    return (
        f'{MARK_START}<div class="dirbar{" dirbar--flow" if flow else ""}" role="navigation" aria-label="Directories">'
        '<div class="dirbar-in"><span class="dirbar-label">Directories</span>'
        + "".join(links)
        + '<button type="button" class="dirbar-search" aria-expanded="false" aria-controls="dirbarPanel">'
        f'{_SEARCH_ICON}<span class="dirbar-search-word">Search</span></button></div>'
        '<div class="dirbar-panel" id="dirbarPanel" hidden><div class="dirbar-panel-in">'
        '<label for="dirbarQ">Find an official or a business by name</label>'
        '<input id="dirbarQ" type="search" autocomplete="off" autocapitalize="words" spellcheck="false" '
        'enterkeyhint="go" placeholder="e.g. Kerry Devine or Battlefield Coffee">'
        '<p class="dirbar-status" aria-live="polite"></p><ul class="dirbar-results"></ul>'
        '<div class="dirbar-more"></div></div></div></div>'
        + ("" if flow else '<div class="dirbar-spacer" aria-hidden="true"></div>')
        + MARK_END
    )
