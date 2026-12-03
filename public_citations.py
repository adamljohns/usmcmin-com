"""Public wording for footnotes that were written as staff research notes.

Some footnotes in data/scorecard.json carry a research journal entry as both
`title` and `excerpt` ("kind: party_platform ... HTTP 200 this hop ...").
generate-profiles.py prints those fields on the public profile. This module
turns them into a short source name and a plain-English excerpt at render time.

data/scorecard.json is never changed: no score, link, date or archive moves.
Quotations are copied character for character. Two disclosures are always kept:
that an answer came from a party platform and not from the candidate, and that
no statement by the candidate was found.

Entries containing the staff word "hop", or one of a wider set of research
markers (internal tag fields like "kind: party_platform_state", rubric
question codes like "q0"/"q1", "leftover", "HTTP 200", category-field
fragments like "_of_life"/"_marriage", and similar process shorthand that was
never meant for a reader) are touched. Every other footnote is returned
exactly as stored. (CID MBP-1203-CITE-WIDE, 2026-12-03: widened from the
first pass's "hop"-only trigger. Each added marker was checked against every
real footnote in data/scorecard.json before shipping: it either never fires
alone without a stronger marker also present, or every case where it does
fire is genuine staff shorthand, not a false positive on real quoted policy
text such as "stem-cell research" or "Q1 budget". Ambiguous words that DID
show real false positives in that check ("cell", "mill", "overlay", "scores ",
"SoL", "SPA", "unused", "redirected", "not a second") were deliberately left
out of the trigger; they only cause a reword when a stronger marker is also
present in the same footnote. Footnotes where only one of those ambiguous
words fires, with no stronger marker, are left untouched and listed for a
human pass in the staff-only review file (not shipped in this repo):
~/.openclaw/workspace/reports/citation-wide-review-2026-12-03.md.)
"""
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlparse

# Strong, low-false-positive internal-process markers (see module docstring
# for how each one was vetted against the live data before being added).
_WIDE_MARKERS = (
    r'\bkind\s*[:=]\s*\w+|\bkind[\s:=]+(?:party_platform\w*|individual|campaign|affiliated|fec_opensecrets_search)\b|'
    r'_of_life|_marriage|_sovereignty|_immigration|_justice|_defense|_liberty|_integrity|'
    r'HTTP \d{3}|not disavowed|blank >|\(fetched|one slug|not-run|Hide headline|party-platforms\.json|=score|'
    r'q-index|pdftotext|party-null|\bstate map\b|\bleftovers?\b|\bq\d\b|\brubric\b|this turn\b|\bparty_platform\b'
)
STAFF = re.compile(r'\bhop\b|' + _WIDE_MARKERS, re.I)
_PLATFORM = re.compile(r'kind\s*[:=]\s*party_platform|^Scored from', re.I)

# What must never reach the page. Tests and the residue check below use it.
JARGON = re.compile(
    r"\bhop\b|\bleftovers?\b|HTTP \d{3}|pdftotext|/tmp/|\bq\d\b|q-index|party-platforms\.json|\bunused\b|"
    r"\bSPA\b|\bkind:|\bcells?\b|\boverlay\b|one slug|\bSoL\b|\bstate map\b|blank >|_of_life|_marriage|"
    r"_sovereignty|_justice|_defense|_immigration|_integrity|_liberty|\bscores? |not-run|\bmill\b|=score|not disavowed|party-null|Hide headline|not a second|Do not invent|\(fetched|redirected", re.I)

# --- source names -----------------------------------------------------------

_RNC, _DNC = '2024 Republican Party Platform', '2024 Democratic Party Platform'
_URL_NAMES = [  # first match wins
    ('2024-republican-party-platform', _RNC), ('RNC2024-Platform', _RNC), ('//gop.com/platform', _RNC),
    ('2024-democratic-party-platform', _DNC), ('//democrats.org/', _DNC),
    ('CDP-Platform-2026', 'California Democratic Party 2026 Platform'),
    ('cadem.org/our-platform', 'California Democratic Party 2026 Platform'),
    ('cadem.org/issues', 'California Democratic Party 2026 Platform, issue page'),
    ('cadem.org', 'California Democratic Party website'),
    ('F2019Platform', 'California Republican Party 2019 Platform'), ('cagop.org', 'California Republican Party platform page'),
    ('Amended-2024-Party-Platform', 'Alaska Democratic Party 2024 Platform'),
    ('2026-AKDems-Platform', 'Alaska Democratic Party 2026 Platform'), ('alaskademocrats.org', 'Alaska Democratic Party website'),
    ('alaskagop.net/about/platform', 'Alaska Republican Party Platform'), ('alaskagop.net/platform', 'Alaska Republican Party Platform'),
    ('statement-of-enduring-principles', 'Alaska Republican Party Statement of Enduring Principles'),
    ('alaskagop.net', 'Alaska Republican Party website'),
    ('aldemocrats.org', 'Alabama Democratic Party Principles'), ('algop.org', 'Alabama Republican Party Platform'),
    ('2026-2028_rpa_platform', 'Republican Party of Arkansas Platform 2026-2028'),
    ('arkansasgop.org/platform', 'Republican Party of Arkansas Platform 2026-2028'), ('arkansasgop.org', 'Republican Party of Arkansas website'),
    ('DPA-Platform', 'Democratic Party of Arkansas Platform, 2024-2026 draft'), ('arkdems.org', 'Democratic Party of Arkansas website'),
    ('2025_Platform_Revised', 'North Carolina Republican Party 2025 Platform'), ('colorado.gop', 'Colorado Republican Party website'),
    ('coloradodems.org/platform', 'Colorado Democratic Party Platform'), ('coloradodems.org', 'Colorado Democratic Party website'),
    ('DFL-Action-Agenda', 'Minnesota DFL 2024 Action Agenda'), ('DFL-Ongoing-Platform', 'Minnesota DFL 2024 Ongoing Platform'),
    ('dfl.org', 'Minnesota DFL website'), ('Dem-Party-Platform-2026', 'Indiana Democratic Party 2026 Platform'),
    ('indems.org', 'Indiana Democratic Party website'), ('Platform-2024-reformatted', 'Iowa Democratic Party 2024 Platform'),
    ('iowademocrats.org', 'Iowa Democratic Party documents page'), ('022fb584', 'Missouri Democratic Party Platform'),
    ('KANSAS-REPUBLICAN-PARTY', 'Kansas Republican Party 2026 Platform'), ('KANSAS_DEMS_PLATFORM', 'Kansas Democratic Party Platform'),
    ('lp.org', 'Libertarian Party Platform'), ('mddems.org', 'Maryland Democratic Party website'),
    ('mi.gop', 'Michigan Republican Party website'), ('migop.org', 'Michigan Republican Party website'),
    ('2020-MDP-Platform', 'Michigan Democratic Party 2020 Platform'),
    ('MDP-Resolutions-Packet', 'Michigan Democratic Party resolutions, December 2025'),
    ('Resolutions-MDP-2026', 'Michigan Democratic Party 2026 convention resolutions'),
    ('michigandems.com/mdp-resolutions', 'Michigan Democratic Party resolutions page'), ('michigandems.com', 'Michigan Democratic Party website'),
    ('Republican-Party-of-Minnesota_2026', 'Republican Party of Minnesota 2026 Platform'), ('mngop.com', 'Republican Party of Minnesota website'),
    ('ndgop.org/wp-content/uploads/2023', 'North Dakota Republican Party 2023 Platform'),
    ('NDGOP-Convention', 'North Dakota Republican Party 2026 convention resolutions'), ('ndgop.org', 'North Dakota Republican Party website'),
    ('newmexico.gop', 'Republican Party of New Mexico values page'), ('nmdemocrats.org', 'Democratic Party of New Mexico Platform'),
    ('nhhousedems.org', 'New Hampshire House Democrats candidate page'),
    ('nhhra.org', 'New Hampshire House Republican Alliance platform page'), ('nh.gop', 'New Hampshire Republican Party Platform'),
    ('nhdp.org', 'New Hampshire Democratic Party Platform'), ('njdems.org', 'New Jersey Democratic Party, Our Priorities'),
    ('nygop.org', 'New York Republican State Committee website'), ('ohiodems.org', 'Ohio Democratic Party website'),
    ('ohiogop.org/party-platform', 'Ohio Republican Party Platform'), ('ohiogop.org', 'Ohio Republican Party website'),
    ('pagop.org', 'Pennsylvania Republican Party website'), ('padems.org', 'Pennsylvania Democratic Party website'),
    ('Montana+Democratic+Party+Platform', 'Montana Democratic Party 2022 Platform'), ('montanademocrats.org', 'Montana Democratic Party website'),
    ('sdgop.com/platform', 'South Dakota Republican Party Platform'), ('sdgop.com', 'South Dakota Republican Party website'),
    ('tngop.org', 'Tennessee Republican Party Guiding Principles'), ('vademocrats.org', 'Democratic Party of Virginia website'),
    ('floridadems.org', 'Florida Democratic Party resolutions'),
    ('massdems.org', 'Massachusetts Democratic Party'), ('vtdemocrats.org', 'Vermont Democratic Party'),
    ('ctdems.org', 'Connecticut Democratic Party'),
    ('plannedparenthood', 'Planned Parenthood endorsement page'), ('ppvnm', 'Planned Parenthood endorsement page'),
    ('ballotpedia.org', 'Ballotpedia'), ('ivoterguide.com', 'iVoterGuide'), ('wikipedia.org', 'Wikipedia'),
    ('lgbtqcaucus.legislature.ca.gov', 'California Legislative LGBTQ Caucus'), ('billtrack50', 'BillTrack50'),
    ('mnfamillyvoter', 'Minnesota Family Voter guide'), ('mnfamilyvoter', 'Minnesota Family Voter guide'),
    ('nraila', 'NRA'), ('nrapvf', 'NRA Political Victory Fund'), ('opensecrets', 'OpenSecrets'), ('fec.gov', 'Federal Election Commission'),
    ('daytondailynews', 'Dayton Daily News'), ('spectrumnews', 'Spectrum News'), ('hometownsource', 'Press & News (hometownsource.com)'),
    ('sgfcitizen', 'Springfield Daily Citizen'), ('nrlc.org', 'National Right to Life'), ('naacp', 'NAACP candidate questionnaire'),
    ('vpm.org', 'VPM News'), ('newjerseymonitor', 'New Jersey Monitor'), ('legiscan', 'LegiScan'),
]
_OFFICIAL_HOST = re.compile(
    r'\.gov$|\.state\.\w\w\.us$|asmdc\.org$|pahousegop|pahouse\.com|housedems|indianahouse|ohiohouse|arkansashouse|house\.mn|'
    r'palegis|akleg|assemblydems|gophouse|cohousedems|ilga|repbashline|^(www\.)?rep[a-z]+\.com$|ilhousegop|thecaucus')


def source_title(entry):
    url = entry.get('url') or ''
    for needle, name in _URL_NAMES:
        if needle.lower() in url.lower():
            return name
    host = (urlparse(url).hostname or '').lower()
    if _OFFICIAL_HOST.search(host):
        return 'Official legislative page'
    if re.search(r'campaign|affiliated|individual', (entry.get('excerpt') or '')[:400], re.I):
        return 'Campaign website'
    return entry.get('publisher') or host or 'Source'


# --- quotations -------------------------------------------------------------

_QUOTE = re.compile(r"""(?<![A-Za-z0-9])'(?=[^\s'])(?:[^']|(?<=[A-Za-z])'(?=[A-Za-z])|(?<=s)'(?= [a-z]))+?'(?![A-Za-z0-9])|"[^"]{3,}?"|“[^”]{3,}?”""")


def _mask(text):
    quotes = []

    def keep(m):
        quotes.append(m[0])
        return f'\x01{len(quotes) - 1}\x02'
    return _QUOTE.sub(keep, text), quotes


def _unmask(text, quotes):
    return re.sub('\x01(\\d+)\x02', lambda m: quotes[int(m[1])], text)


def _sentences(masked):
    """Split on sentence ends, also after a closing quotation that ends a sentence."""
    masked = re.sub(r'(\x02)\s+(?=(?:Leftover|Maps|Not leftover|Individual|Affiliated|Campaign|Official|Named|No |Overrides|[A-Z][a-z]+ ))', '\\1.\x03', masked)
    out = []
    for part in masked.split('\x03'):
        out += re.split(r"(?<=[.;])\s+(?=[A-Z0-9\x01(/a-z])(?<!Rep\.\s)(?<!Del\.\s)(?<!Sen\.\s)(?<!Gov\.\s)(?<!St\.\s)(?<!Feb\.\s)(?<!vs\.\s)(?<!U\.S\.\s)", part)
    return [s.strip() for s in out if s.strip()]


# --- party-platform entries -------------------------------------------------

_NAME = re.compile(r'Scored from (?:the )?(.{5,110}?)(?=,? leftover|,? \(| —|\. )')
# "kind: party_platform_state. <Party/State Name> platform (...), fetched ..."
# — the common CM-1203-CITE-WIDE shape that has no "Scored from"/"Source:" cue.
_STATE_NAME = re.compile(r'kind:\s*party_platform(?:_state)?\.\s*(.{5,110}?)(?=,? \(|,? fetched|: ["\x01])')
_NAME_FIX = {
    '2024 Republican National Platform': _RNC, '2024 Democratic National Platform': _DNC,
    'Michigan Democratic Party': 'Michigan Democratic Party resolutions',
    '2025 North Carolina Republican Party Platform Art': '2025 North Carolina Republican Party Platform',
    'official Libertarian Party Platform': 'Libertarian Party Platform',
    'Iowa Democratic Party': 'Iowa Democratic Party Platform',
    'New Jersey Democratic Party Our Priorities': 'New Jersey Democratic Party priorities page',
    'New York Republican State Committee': 'New York Republican State Committee website',
}
# A quotation in one of these sentences describes a web page or a rejected lead.
_NOT_EVIDENCE = re.compile(r'\bunused\b|slogans|PADSC|title-only|HTTP 40\d|wrong state|header|cover |Grades|chrome|party platform\x02', re.I)
_NOT_PLATFORM_QUOTE = re.compile(
    r"Domain registration|Click here|Education - School Choice|put our shared conservative|follows the platform of|"
    r"Second Amendment Right to Keep and Bear Arms'|No Men in Women|making it harder to vote|a tool used for mass|symbol of discrimination|Fetal Heartbeat bills|ban on transgender servicemembers|Fetal personhood laws|Criminalization of abortion")
# The research note says the state party's platform was missing, blocked or silent.
_NO_STATE_TEXT = re.compile(
    r"did not independently|no (?:independently )?(?:mapped|scored)|no (?:PA|PA GOP|PA Democratic|state|ND STATE|leftover)\b[^.;]{0,60}(?:platform|plank|map|issue)|"
    r"(?:gop|GOP|dems|Dems|party|Party|rpk|republican)\S*(?: \S+){0,4} (?:HTTP (?:40\d|202)|ENOTFOUND|CERT_HAS_EXPIRED|TLS|extract-empty|image/png)|"
    r"slogan-only|slogans|rules-only|infrastructure-only|is generic leadership|contact/privacy only|is party history|Not a (?:full )?platform|not a platform")
_SUMMARY = re.compile(r'(?:20\d\d (?:DNC|RNC)(?: [A-Z][A-Za-z]+){0,3}|LGBTQI\+ plank|Body): ([^\x01]{12,400}?)(?= — (?:not|leftover)| party-platforms|(?<! R)\. |\.$|;? democrats\.org)')


def _platform_excerpt(entry):
    raw = entry['excerpt']
    m = _NAME.search(raw)
    name = m[1].strip() if m else ''
    name = _NAME_FIX.get(name, name)
    if not name or name == 'cited official platform':
        src = re.search(r'Source: (?:the )?(.{8,90}?)(?= \(| presented|;|\. )', raw)
        name = src[1] if src else ''
        name = _NAME_FIX.get(name, name)
    if not name:
        st = _STATE_NAME.search(raw)
        name = st[1].strip() if st else ''
        name = _NAME_FIX.get(name, name)
    if not name or JARGON.search(name):
        name = source_title(entry)
    parts = [f"Based on the party's published position, not on the candidate's own words. Source: {name}."]
    masked, quotes = _mask(raw)
    said, summary = [], []
    for s in _sentences(masked):
        if _NOT_EVIDENCE.search(s):
            continue
        for q in re.findall('\x01(\\d+)\x02', s):
            q = quotes[int(q)]
            if len(q.split()) >= 4 and q not in said and not JARGON.search(q) and not _NOT_PLATFORM_QUOTE.search(q):
                said.append(q)
    for m in _SUMMARY.finditer(masked):
        t = m[1].strip(' ;')
        if not JARGON.search(t) and t not in summary:
            summary.append(t)
    if said:
        parts.append('It says: ' + ' '.join(q if q[-2] in '.!?' else q + (';' if q is not said[-1] else '.') for q in said))
    elif summary:
        parts.append('In summary: ' + '; '.join(summary) + '.')
    if name in (_RNC, _DNC) and _NO_STATE_TEXT.search(re.sub(r'(?:www\.)?gop\.com\S*|democrats\.org\S*', '', raw)):
        parts.append('The national platform was used where we had no state party platform text answering the question.')
    if re.search(r'No individual[^.]{0,40}statement', raw):
        parts.append('We found no statement by the candidate on the question.')
    elif re.search(r'No (?:individual )?(?:distancing|disavowal)', raw):
        parts.append('We found no statement by the candidate departing from the platform.')
    # Return the same name used in "Source: {name}" above so the clickable
    # footnote title and the body text never disagree (CM-1203-CITE-WIDE: the
    # title used to be computed separately via source_title() and could show
    # a bare CDN host like "cdn.prod.website-files.com" while the body said
    # "Source: Maine Republican Party platform").
    return name, ' '.join(parts)


# --- everything else: campaign pages, endorsements, official records --------

_SCRUB = [(re.compile(a), b) for a, b in [
    (r'^kind: \w+\. ?', ''),
    (r'^(?:Individual|Affiliated|Campaign)(?:/\w+)?(?: leftover)?(?: endorsement)? (?:override|still-listed)\. ?', ''),
    (r'^Individual leftover STATE fill\. ?', ''), (r'^Individual leftover override\. ?', ''),
    (r'^Own words,\s*\S+\s+fetched \d{4}-\d{2}-\d{2},?\s*', 'Campaign issues page, '),
    (r',?\s*\bfetched \d{4}-\d{2}-\d{2}\b,?\s*', ' '),
    (r' ?\((?:fetched this hop|affiliated, this hop|fetched|assigned campaign URL|issues URL redirected)\)', ''),
    (r'\(silence=consent; still listed / not disavowed\)|\(not disavowed\)|\(still-listed; not disavowed\)', ''),
    (r' still listed / not disavowed', ''), (r' ?\((?:still published this hop, not disavowed)\)', ''),
    (r',? ?HTTP 200(?: redirected [\w.]+)?', ''), (r' this (?:hop|turn)\b', ''), (r' still-listed(?=:)', ''),
    (r'\((?:title) [^)]*\)', ''),
    (r'\bAffiliated/(?=\w)', ''), (r'\bAffiliated (?=\w)', ''), (r'\bCampaign/individual(?: \+ affiliated official)?', 'Campaign website'),
    (r'\bIndividual/campaign\b', 'Campaign website'),
    (r'\bPPAV\b', 'Planned Parenthood Advocates of Virginia'), (r'\bPPVNM\b', 'Planned Parenthood Votes New Mexico'),
    (r'\bPPADMV PAC\b', 'Planned Parenthood Advocates DC, Maryland and Virginia PAC'), (r'\bTAPP\b', 'Tennessee Advocates for Planned Parenthood'),
    (r'\bPPAA-AK\b', 'Planned Parenthood Alliance Advocates (Alaska)'), (r'\bIHR\b', 'Indiana House Republicans'),
    (r'\bBallotpedia(?:\.org/| )([A-Z]\w+?)_(\w+)(?: bio\w*)?', lambda m: 'Ballotpedia (' + m[1] + ' ' + m[2].replace('_', ' ') + ')'),
    (r' — (?:affiliated )?(?:not )?(?:leftover|affiliated)\b.*$', '.'), (r' — still-listed=score', ''),
    (r'^(Campaign|Official)(?: site)? (home|about|issues|priorities|accomplishments)(?= |:)', r'\1 \2 page'), (r'page page', 'page'),
    (r'^(Campaign|Official) /?(values|plan|home|service|issues)/?(?= |:)', r'\1 \2 page'), (r'(?:(?<= )|^)/(service|priorities|issues|about)(?=:)', r'\1 page'),
    (r' Personhood/sanctity from conception through life\.?$| ?Right to life, not abortion-access\.?$', ''), (r'^Personhood/sanctity from.*|^Right to life, not abortion.*|^Honor/affiliation.*', ''),
    (r'\bOfficial affiliated\b', 'Official'), (r'^Campaign sentence via named local coverage: hometownsource\.com ', ''), (r' with tenant list including ', ', and lists '),
    (r'\bhouse\.mn\.gov/members/\S+ — ', ''), (r' \((?:gc\.nh\.gov/|nhhousedems\.org/|pid=)[^)]*\)', ''), (r': quoted (?=\x01)', ': '), (r' still lists ', ' lists '), (r' still listed\b', ''),
    (r'\bleftover (?=campaign:)', ''), (r'^official\b', 'Official'), (r'^campaign\b', 'Campaign'),
]]
_OVERRIDES = re.compile(r'\b[Oo]verrides?\b')
_FRAG = re.compile(r'^[\w./-]+(?: (?:and|\+) [\w./-]+)*[.;:]?$')


# Sentences without a quotation that still say what the source shows.
_FACT = re.compile(r'Planned Parenthood[^.]*(?:lists?|champions)|Caucus|votes for the PRO Act|voted no|is a co-author|among House authors|Right to Life|lists support', re.I)
_TAIL = re.compile(r"(?<=[\x02.)]);? ?(?:—|\(|;) ?(?:not|no|still|SOFT|Assembly office|affiliated|leftover)\b.*$", re.I)


def _other_excerpt(entry):
    raw = entry['excerpt']
    hand = _hand_worded().get(key(raw))
    if hand is not None:
        return hand
    masked, quotes = _mask(raw)
    for rx, to in _SCRUB[:4]:
        masked = rx.sub(to, masked)
    kept = []
    for s in _sentences(masked):
        if re.search(r'\bunused\b|blank >|[Ss]ilence ?=|Dual-office|Named (?:office|bill)|one slug|still-listed ?= ?score', s):
            continue
        for rx, to in _SCRUB:
            s = rx.sub(to, s)
        s = re.sub(r' \((?:leftover|SoL|HD?-)[^)]*\)', '', s)
        s = _TAIL.sub('', s)
        s = re.sub(r'\s+([,.;:)])', r'\1', re.sub(r'\s{2,}', ' ', s)).strip(' ,')
        if not ('\x01' in s or _FACT.search(s)) or JARGON.search(s) or re.search(r'\b[Oo]verrides?\b|^No |^Not ', s):
            continue
        kept.append(s)
    text = ' '.join(kept)
    text = re.sub(r'\b[Pp]age(?: page)+\b', 'page', text)
    text = re.sub(r'\b(Campaign|Official) (home|about|issues|priorities|accomplishments)(?=:|$)', r'\1 \2 page', text)
    text = re.sub(r'^Campaign: ', 'Campaign website: ', text)
    text = _unmask(text, quotes)
    text = re.sub(r"""([.!?…]['"”’]{1,2})\.(?=\s|$)""", r'\1', text).rstrip(' ;,:')
    if text and text[-1] not in '.!?\'"”’)':
        text += '.'
    # Anything still carrying shorthand is left out; the link itself always stays.
    if JARGON.search(_QUOTE.sub('', text)):
        return ''
    return text


def key(raw):
    return hashlib.sha1(raw.encode()).hexdigest()[:12]


_HAND = None


def _hand_worded():
    """Wording written by hand where the rules lose the point: sha1 prefix of the stored text -> excerpt."""
    global _HAND
    if _HAND is None:
        path = Path(__file__).resolve().parent / 'data' / 'citation-wording.json'
        _HAND = json.loads(path.read_text()) if path.exists() else {}
    return _HAND


def public_citation(entry):
    """Return (title, excerpt) to print for one footnote."""
    title, excerpt = entry.get('title') or '', entry.get('excerpt') or ''
    if not (STAFF.search(title) or STAFF.search(excerpt)):
        return title, excerpt
    e = dict(entry, excerpt=excerpt or title)
    if _PLATFORM.search(e['excerpt'][:300]):
        name, body = _platform_excerpt(e)
        return name, body
    return source_title(e), _other_excerpt(e)
