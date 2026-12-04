#!/usr/bin/env python3
"""
fxbg-portraits-apply-2026-12-04.py — CID SRC-1204-FXBG-PORTRAITS

Applies official-portrait photos for sitting Fredericksburg (city of)
officials, sourced from the city's own government website (and, for
School Board members, Fredericksburg City Public Schools' own website).

Per Adam's (Principal/publisher) decision, 2026-12-04: official portraits
published by a local government on its own website may be used for that
government's sitting officials, with source and credit recorded; removed
on request from the official or the government.

Source files were already fetched (browser tool, live-personal profile,
to get past the city site's Cloudflare block) into SOURCE_DIR. This
script only converts + resizes to the repo's existing photo convention
(assets/photos/{state}/{slug}.jpg, max-width 400px, same as
optimize-photos.py) and sets the scorecard `photo` field. It is
idempotent: skips any slug whose photo field already points at the
target path AND whose target file already exists, unless --force.

Usage:
    python3 scripts/fxbg-portraits-apply-2026-12-04.py --dry
    python3 scripts/fxbg-portraits-apply-2026-12-04.py
    python3 scripts/fxbg-portraits-apply-2026-12-04.py --force
"""
import json
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).parent.parent
SCORECARD = BASE / 'data' / 'scorecard.json'
PHOTOS_DIR = BASE / 'assets' / 'photos' / 'va'
SOURCE_DIR = Path('/tmp/fxbg-portraits-src')

# Follow-up pass, 2026-12-04 (CID SRC-1204-FXBG-PORTRAITS-2): the three
# officials the first pass left with initials (checked city/board bio
# pages only, per that pass's notes). Adam asked for a wider search within
# official-only sources. Found via:
#   - Cowles: the city's own alternate directory template
#     (/Directory/Home/SingleStaff?EID=376), which embeds an actual photo
#     where the /m/directory/employee?eid=376 mobile template the first
#     pass checked does not (same underlying city CMS, different skin).
#   - Humphries: not on her individual bio page (confirmed still no photo
#     there — it serves a generic ProfilePlaceholder.png), but IS on the
#     Commonwealth's Attorney Office department page
#     (fredericksburgva.gov/330/Commonwealths-Attorney), alt="Libby
#     Humphries", served from the same city ImageRepository CMS.
#   - Carter: Fredericksburg City Public Schools' own swearing-in
#     announcement, posted 2026-12-04 (the same day he took his oath),
#     syndicated to each school's SmartSites feed (fetched via
#     les.fxbgschools.us); image alt="Justin Carter", hosted on FCPS's
#     own ParentSquare CDN (posts.parentsquare.com), same official-comms
#     family as the 5 already-used school board photos.
SOURCE_DIR2 = Path('/tmp/fxbg-portraits-src-pt2')

MAX_WIDTH = 400
QUALITY = 78  # matches optimize-photos.py's 75 default, slightly higher
              # since these are freshly downsized from large originals

# id -> (slug, source filename, source page URL, image URL, credit line)
RECORDS = {
    '151': ('kerry-devine', 'kerry-devine.jpg',
            'https://www.fredericksburgva.gov/691/Kerry-P-Devine-Mayor',
            'https://www.fredericksburgva.gov/ImageRepository/Document?documentId=22260',
            'Photo: City of Fredericksburg'),
    '152': ('charlie-frye-jr', 'charlie-frye-jr.jpg',
            'https://www.fredericksburgva.gov/674/Charlie-L-Frye-Jr-Ward-4',
            'https://www.fredericksburgva.gov/ImageRepository/Document?documentId=22258',
            'Photo: City of Fredericksburg'),
    '178': ('jannan-holmes', 'jannan-holmes.jpg',
            'https://www.fredericksburgva.gov/1944/Jannan-W-Holmes-At-Large',
            'https://www.fredericksburgva.gov/ImageRepository/Document?documentId=26606',
            'Photo: City of Fredericksburg'),
    '179': ('will-mackintosh', 'will-mackintosh.jpg',
            'https://www.fredericksburgva.gov/1943/Will-B-Mackintosh-At-Large',
            'https://www.fredericksburgva.gov/ImageRepository/Document?documentId=26608',
            'Photo: City of Fredericksburg'),
    '180': ('susanna-finn', 'susanna-finn.jpg',
            'https://www.fredericksburgva.gov/2098/Susanna-R-Finn-Ward-3',
            'https://www.fredericksburgva.gov/ImageRepository/Document?documentId=29275',
            'Photo: City of Fredericksburg'),
    '8428': ('matt-rowe-fxbg', 'matt-rowe-fxbg.jpg',
              'https://www.fredericksburgva.gov/2188/Matt-D-Rowe-Ward-1',
              'https://www.fredericksburgva.gov/ImageRepository/Document?documentId=31038',
              'Photo: City of Fredericksburg'),
    '8429': ('joy-crump-fxbg', 'joy-crump-fxbg.jpg',
              'https://www.fredericksburgva.gov/1800/Joy-Y-Crump-Ward-2',
              'https://www.fredericksburgva.gov/ImageRepository/Document?documentId=31037',
              'Photo: City of Fredericksburg'),
    '200': ('andy-wolfenbarger', 'andy-wolfenbarger-source.jpg',
             'https://www.fxbgschools.us/school-board-home',
             'https://files.smartsites.parentsquare.com/11561/_variants/contain-750w/pbto8b4l34li8ppefdj.jpg',
             'Photo: Fredericksburg City Public Schools'),
    '201': ('kathleen-katie-pomeroy', 'kathleen-pomeroy-source.png',
             'https://www.fxbgschools.us/school-board-home',
             'https://files.smartsites.parentsquare.com/11561/_variants/contain-750w/3bkno6m4i06q9lpfnhp.png',
             'Photo: Fredericksburg City Public Schools'),
    '202': ('annie-langdon', 'annie-langdon-source.jpg',
             'https://www.fxbgschools.us/school-board-home',
             'https://files.smartsites.parentsquare.com/11561/_variants/contain-750w/7lgrrplq229tbgoeehl.jpg',
             'Photo: Fredericksburg City Public Schools'),
    '203': ('malvina-rollins-kay', 'malvina-rollins-kay-source.jpg',
             'https://www.fxbgschools.us/school-board-home',
             'https://files.smartsites.parentsquare.com/11561/_variants/contain-750w/28ropps2bo629ejabkb.jpg',
             'Photo: Fredericksburg City Public Schools'),
    '205': ('molly-mcfadden', 'molly-mcfadden-source.png',
             'https://www.fxbgschools.us/school-board-home',
             'https://files.smartsites.parentsquare.com/11561/_variants/contain-750w/bf9j62hnmqft0ccllnk.png',
             'Photo: Fredericksburg City Public Schools'),
}

RECORDS2 = {
    '8589': ('rashawn-cowles', 'rashawn-cowles-source.jpg',
             'https://www.fredericksburgva.gov/Directory/Home/SingleStaff?EID=376',
             'https://www.fredericksburgva.gov/ImageRepository/Document?documentID=31175',
             'Photo: City of Fredericksburg'),
    '172': ('libby-humphries', 'libby-humphries-source.jpg',
            'https://www.fredericksburgva.gov/330/Commonwealths-Attorney',
            'https://www.fredericksburgva.gov/ImageRepository/Document?documentId=20415',
            'Photo: City of Fredericksburg'),
    '9165': ('justin-carter', 'justin-carter-source.jpg',
              'https://les.fxbgschools.us/index.php?pageID=smartSiteFeed&psqFeed=true&articleID=98943466',
              'https://posts.parentsquare.com/inline_images_c18b7d5351432a26_1796413432915-IMG_3950.jpeg',
              'Photo: Fredericksburg City Public Schools'),
}

# Prior checks (still true as of this follow-up for the first pass's own
# bio-page-only search; superseded for these 3 ids by RECORDS2 above):
#   172  Libby Humphries (Commonwealth's Attorney) — bio page has no image
#   8589 Rashawn Cowles (Sheriff) — bio/directory page has no image
#   9165 Justin Carter (School Board, At-Large) — listed on the School
#        Board roster page with no accompanying photo


def sips_convert(src: Path, dst: Path) -> bool:
    """Resize to MAX_WIDTH (preserving aspect, never upscaling) and
    write as JPEG at QUALITY, matching optimize-photos.py's convention."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix('.tmp.jpg')
    cmd = [
        'sips', '-Z', str(MAX_WIDTH),
        '-s', 'format', 'jpeg',
        '-s', 'formatOptions', str(QUALITY),
        str(src), '--out', str(tmp),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f'    sips failed: {r.stderr.strip()}')
        return False
    if not tmp.exists() or tmp.stat().st_size < 500:
        print('    sips produced no/empty output')
        return False
    tmp.replace(dst)
    return True


def main():
    dry = '--dry' in sys.argv
    force = '--force' in sys.argv

    data = json.loads(SCORECARD.read_text(encoding='utf-8'))
    cands = data['candidates'] if isinstance(data, dict) and 'candidates' in data else data
    by_id = {str(c.get('id')): c for c in cands}

    changed = 0
    skipped = 0
    missing_src = 0

    def process(records, source_dir, cid_tag):
        nonlocal changed, skipped, missing_src
        for cid, (slug, srcname, page_url, img_url, credit) in records.items():
            c = by_id.get(cid)
            if c is None:
                print(f'[{cid}] NOT FOUND in scorecard — skipping')
                continue
            target_rel = f'assets/photos/va/{slug}.jpg'
            target_abs = BASE / target_rel
            src_abs = source_dir / srcname

            already = c.get('photo') == target_rel and target_abs.exists()
            if already and not force:
                print(f'[{cid}] {slug}: already set + file exists — skip (idempotent)')
                skipped += 1
                continue

            if not src_abs.exists():
                print(f'[{cid}] {slug}: MISSING source file {src_abs} — skip')
                missing_src += 1
                continue

            print(f'[{cid}] {slug}: {"(dry) " if dry else ""}convert {src_abs.name} -> {target_rel}')
            if dry:
                changed += 1
                continue

            if not sips_convert(src_abs, target_abs):
                print(f'    FAILED converting {slug}')
                continue

            c['photo'] = target_rel
            # Record provenance in notes, repo convention (dated bracket tag)
            note = (f'[2026-12-04 {cid_tag}] Photo added from official '
                    f'page: {page_url} (image: {img_url}). {credit}. Retrieved 2026-12-04.')
            notes = c.get('notes') or ''
            if cid_tag not in notes:
                c['notes'] = (notes + ' ' + note).strip() if notes else note
            changed += 1

    process(RECORDS, SOURCE_DIR, 'SRC-1204-FXBG-PORTRAITS')
    process(RECORDS2, SOURCE_DIR2, 'SRC-1204-FXBG-PORTRAITS-2')

    if dry:
        print(f'\nDRY RUN — would change {changed}, skip {skipped}, missing-src {missing_src}')
        return

    if changed:
        SCORECARD.write_text(
            json.dumps(data, indent=2, ensure_ascii=False) + '\n',
            encoding='utf-8',
        )
        print(f'\nWrote scorecard.json — changed {changed}, skipped {skipped}, missing-src {missing_src}')
    else:
        print(f'\nNo changes needed — skipped {skipped}, missing-src {missing_src}')


if __name__ == '__main__':
    main()
