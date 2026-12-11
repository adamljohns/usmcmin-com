#!/usr/bin/env python3
"""tier_classify.py — shared office-tier classifier + rubric helpers for v5.0.

Single source of truth for federal/state/local classification and the
per-tier rubric (which categories count, and their pillar). Imported by
generate-profiles.py and build-search-index.py so card scores and profile
scores never diverge.
"""
import re


def classify_office_tier(c, *, title_only=False):
    """Return the one resolved federal/state/local tier for a record.

    Resolution order is deliberately shared by every Python builder:
      1. a valid per-record ``office_tier`` override;
      2. a recognized office-title signal;
      3. the record's own ``level`` when it is already local or state;
      4. jurisdiction, then the historical state fallback.

    ``title_only=True`` is an audit mode: it skips overrides/fallbacks and
    returns only a tier explicitly recognized in the free-text title (or
    ``None``).  It lets the level-review report identify genuine title/record
    conflicts without maintaining a second classifier.
    """
    if not title_only:
        override = (c.get('office_tier') or '').lower()
        if override in ('federal', 'state', 'local'):
            return override
    office = c.get('office') or ''
    if not office:
        if title_only:
            return None
        level = (c.get('level') or '').lower()
        if level in ('state', 'local'):
            return level
        if level == 'state-executive':
            return 'state'
        if level in ('executive', 'judicial'):
            return 'federal'
        jur = (c.get('jurisdiction') or '').lower()
        if 'executive branch' in jur or 'judicial branch' in jur:
            return 'federal'
        return 'state'
    o = office.lower()
    # Local signals are evaluated on the leading/current office phrase only.
    # Parenthetical and dot/dash suffixes commonly describe a former local job
    # on an otherwise federal or state record.
    head = re.split(r'\s*(?:\(|·|—|–|;)\s*', o, maxsplit=1)[0]

    # Local body names come first so a role such as "President of the Board of
    # Supervisors" is not mistaken for President of the United States.
    if re.search(r'\b(?:city|town|borough|common|dc) council\b|'
                 r'\bcity commission(?:er)?\b|'
                 r'\bboard of (?:supervisors|aldermen|education)\b|'
                 r'\bschool board\b|'
                 r'\bcounty (?:commissioner|supervisor|judge|board)\b|'
                 r'\bsupervisor of elections\b|'
                 r'\bclerk of (?:the )?circuit court\b|'
                 r'\btax collector\b|\bproperty appraiser\b|'
                 r'\b(?:district|county|state\'?s|circuit|commonwealth\'?s) attorney\b|'
                 r'\bsheriff\b|\bcity (?:clerk|attorney)\b|'
                 r'\bmayor\b|\bpolice chief\b|\bchief of police\b', head):
        return 'local'

    # State legislative leaders can carry the bare word "President"; the
    # chamber phrase, not that word alone, determines their tier.
    if re.search(r'\bpresident(?: pro tempore)? of (?:the )?(?:[a-z .-]+ )?senate\b|'
                 r'\bsenate president(?: pro tempore)?\b', head):
        return 'state'
    # State executive names that contain "Secretary of" must be carved out
    # before the federal cabinet pattern below.
    if (re.search(r'^attorney general$|state attorney general|secretary of state|'
                  r'state treasurer|state auditor|state comptroller', o)
            and 'u.s.' not in o and 'united states' not in o):
        return 'state'

    # Do not use the bare word "president": it also appears in state/local
    # body titles and in narrative phrases such as "presidential candidate".
    if re.search(r'\b(president of the united states|u\.?s\.?\s+president|vice president|'
                 r'u\.?s\.?\s+sen|u\.?s\.?\s+hous|u\.?s\.?\s+rep|'
                 r'united states sen|united states hous|united states rep|secretary of|'
                 r'acting attorney general|attorney general of the united states|'
                 r'director of|administrator of|ambassador|chief of staff|deputy chief of staff|'
                 r'homeland security advisor|chief justice|associate justice.+supreme court|'
                 r'special envoy)', o):
        return 'federal'

    if re.search(r'\bgovernor\b|^lt\.?\s+governor|lieutenant governor|'
                 r'state senator|state senate|state representative|state hous|'
                 r'state assembl|^delegate$|delegate \(|house of delegates', o):
        return 'state'
    if 'state supreme court' in o or re.search(r'(chief justice|justice).+state', o):
        return 'state'

    if title_only:
        return None

    # A stored level is the authoritative fallback when the title simply has
    # no recognized signal.  This is especially important for local boards
    # and county constitutional offices with uncommon titles.
    level = (c.get('level') or '').lower()
    if level in ('state', 'local'):
        return level
    if level == 'state-executive':
        return 'state'
    if level in ('executive', 'judicial'):
        return 'federal'

    jur = (c.get('jurisdiction') or '').lower()
    if 'executive branch' in jur or 'judicial branch' in jur:
        return 'federal'
    return 'state'


def category_in_tier(cat, tier):
    """True if this category belongs to the given tier's rubric.
    Categories carry a `pillars` map ({tier: pillar_key}); absence of `pillars`
    (legacy) defaults to 'in every tier' for back-compat."""
    pillars = cat.get('pillars')
    if pillars is None:
        return True
    return tier in pillars


def category_pillar(cat, tier):
    """Return the pillar key ('god_first' | 'america_first' | 'state_first' |
    'local_first') for this category at the given tier, or None if not in the
    tier's rubric. Falls back to the legacy `tier` field for federal."""
    pillars = cat.get('pillars')
    if pillars is None:
        # Legacy record with no pillars map at all: the old `tier` field is
        # the federal pillar. A category that HAS a pillars map and does not
        # list this tier is out of the rubric (2026-12-10: the old fallback
        # counted public_justice for federal officials here, so the search
        # index disagreed with the profile page for 17 of them).
        return cat.get('tier') if tier == 'federal' else None
    return pillars.get(tier)


def tier_label(cat, tier):
    """v5.6 — Return the tier-specific category label for display.

    Federal uses the canonical `label`. State/local prefer `label_state` /
    `label_local` if present (drill-down: 'Sanctity of Life — Protect the
    Vulnerable' at local), else fall back to canonical.

    Implements Adam's per-tier rubric drill-down so state-rep / city-council
    profiles visibly show tier-tailored framing rather than identical
    federal labels."""
    if tier == 'state':
        return cat.get('label_state') or cat.get('label', '')
    if tier == 'local':
        return cat.get('label_local') or cat.get('label', '')
    return cat.get('label', '')


def tier_description(cat, tier):
    """v5.6 — Return the tier-specific category description for display.

    Federal uses canonical `description`; state/local prefer
    `description_state` / `description_local` if present. Used on category
    deep-dive pages so each tier's variant shows what THAT office actually
    decides at that level (state abortion code vs local DA priorities,
    etc.) rather than a generic federal-framed description."""
    if tier == 'state':
        return cat.get('description_state') or cat.get('description', '')
    if tier == 'local':
        return cat.get('description_local') or cat.get('description', '')
    return cat.get('description', '')
