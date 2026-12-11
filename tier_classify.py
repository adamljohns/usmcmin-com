#!/usr/bin/env python3
"""tier_classify.py — shared office-tier classifier + rubric helpers for v5.0.

Single source of truth for federal/state/local classification and the
per-tier rubric (which categories count, and their pillar). Imported by
generate-profiles.py and build-search-index.py so card scores and profile
scores never diverge.
"""
import re


def classify_office_tier(c):
    """v4.1+ — return 'federal' | 'state' | 'local' for a candidate based on office.
    Mirror of apply-tier-applicability.py's classifier (kept inline here to avoid
    package-imports). Updates to this function should also update the apply
    script's version.

    v5.7 (four-grades-fix, 2026-12-10) — an explicit per-record `office_tier`
    override, when present and one of the three valid tiers, wins over the
    free-text `office` guess below. For the rare record whose office string
    names a second office (e.g. a sitting Senator who is also the Governor-
    elect) the classifier below picks the tier of whichever office its regex
    sees first, not the record's own level. `office_tier` lets a human pin the
    correct tier without having to rewrite the regexes for everyone else."""
    override = c.get('office_tier')
    if override in ('federal', 'state', 'local'):
        return override
    office = c.get('office') or ''
    if not office:
        jur = (c.get('jurisdiction') or '').lower()
        if 'executive branch' in jur or 'judicial branch' in jur:
            return 'federal'
        return 'state'
    o = office.lower()
    if re.search(r'\bcity council\b|\btown council\b|\bborough council\b|'
                 r'\bschool board\b|\bboard of education\b', o):
        return 'local'
    if re.search(r'\b(president|vice president|u\.?s\.?\s+sen|u\.?s\.?\s+hous|u\.?s\.?\s+rep|'
                 r'united states sen|united states hous|united states rep|secretary of|'
                 r'acting attorney general|attorney general of the united states|'
                 r'director of|administrator of|ambassador|chief of staff|deputy chief of staff|'
                 r'homeland security advisor|chief justice|associate justice.+supreme court|'
                 r'special envoy)', o):
        if (re.search(r'^attorney general$|state attorney general|secretary of state|'
                      r'state treasurer|state auditor|state comptroller', o)
                and 'u.s.' not in o and 'united states' not in o):
            return 'state'
        return 'federal'
    if re.search(r'\bgovernor\b|^lt\.?\s+governor|lieutenant governor|'
                 r'state senator|state senate|state representative|state hous|'
                 r'state assembl|^delegate$|delegate \(', o):
        return 'state'
    if re.search(r'^attorney general$|secretary of state$|state treasurer|state auditor|'
                 r'state comptroller', o):
        return 'state'
    if 'state supreme court' in o or re.search(r'(chief justice|justice).+state', o):
        return 'state'
    if re.search(r'\bmayor\b|\bpolice chief\b|\bchief of police\b|city council|city commission|town council|borough council|'
                 r'county (commissioner|supervisor|judge|board)|'
                 r'school board|board of education|'
                 r'district attorney|county attorney|state\'?s attorney|circuit attorney|'
                 r'sheriff|city clerk|city attorney|'
                 r'commonwealth\'?s attorney', o):
        return 'local'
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
