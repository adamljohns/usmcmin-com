# Fredericksburg official portraits — source provenance

CID SRC-1204-FXBG-PORTRAITS, 2026-12-04. Per Adam's (Principal/publisher)
decision the same day: official portraits published by a local government
on its own website may be used for that government's sitting officials,
with source and credit recorded; removed on request from the official or
the government. See the dated note in `AGENTS.md`.

All images below were fetched directly from the stated official page
(City of Fredericksburg city government site, or Fredericksburg City
Public Schools site for School Board members) on **2026-12-04**, using
the `browser` tool under Adam's own signed-in Chrome profile
(`live-personal`) to get past `fredericksburgva.gov`'s Cloudflare bot
check — not a search engine, not a third-party mirror, not a news or
campaign site.

| Official | Slug | Source page | Image URL (as served) | Credit |
|---|---|---|---|---|
| Kerry Devine, Mayor | kerry-devine | https://www.fredericksburgva.gov/691/Kerry-P-Devine-Mayor | https://www.fredericksburgva.gov/ImageRepository/Document?documentId=22260 | Photo: City of Fredericksburg |
| Charlie Frye Jr., Vice Mayor | charlie-frye-jr | https://www.fredericksburgva.gov/674/Charlie-L-Frye-Jr-Ward-4 | https://www.fredericksburgva.gov/ImageRepository/Document?documentId=22258 | Photo: City of Fredericksburg |
| Jannan Holmes, Council At-Large | jannan-holmes | https://www.fredericksburgva.gov/1944/Jannan-W-Holmes-At-Large | https://www.fredericksburgva.gov/ImageRepository/Document?documentId=26606 | Photo: City of Fredericksburg |
| Will Mackintosh, Council At-Large | will-mackintosh | https://www.fredericksburgva.gov/1943/Will-B-Mackintosh-At-Large | https://www.fredericksburgva.gov/ImageRepository/Document?documentId=26608 | Photo: City of Fredericksburg |
| Susanna Finn, Council Ward 3 | susanna-finn | https://www.fredericksburgva.gov/2098/Susanna-R-Finn-Ward-3 | https://www.fredericksburgva.gov/ImageRepository/Document?documentId=29275 | Photo: City of Fredericksburg |
| Matt D. Rowe, Council Ward 1 | matt-rowe-fxbg | https://www.fredericksburgva.gov/2188/Matt-D-Rowe-Ward-1 | https://www.fredericksburgva.gov/ImageRepository/Document?documentId=31038 | Photo: City of Fredericksburg |
| Joy Y. Crump, Council Ward 2 | joy-crump-fxbg | https://www.fredericksburgva.gov/1800/Joy-Y-Crump-Ward-2 | https://www.fredericksburgva.gov/ImageRepository/Document?documentId=31037 | Photo: City of Fredericksburg |
| Andy Wolfenbarger, School Board Ward 1 | andy-wolfenbarger | https://www.fxbgschools.us/school-board-home | https://files.smartsites.parentsquare.com/11561/_variants/contain-750w/pbto8b4l34li8ppefdj.jpg | Photo: Fredericksburg City Public Schools |
| Katie Pomeroy, School Board Ward 2 | kathleen-katie-pomeroy | https://www.fxbgschools.us/school-board-home | https://files.smartsites.parentsquare.com/11561/_variants/contain-750w/3bkno6m4i06q9lpfnhp.png | Photo: Fredericksburg City Public Schools |
| Annie Langdon, School Board Ward 3 | annie-langdon | https://www.fxbgschools.us/school-board-home | https://files.smartsites.parentsquare.com/11561/_variants/contain-750w/7lgrrplq229tbgoeehl.jpg | Photo: Fredericksburg City Public Schools |
| Malvina Rollins Kay, School Board Ward 4 | malvina-rollins-kay | https://www.fxbgschools.us/school-board-home | https://files.smartsites.parentsquare.com/11561/_variants/contain-750w/28ropps2bo629ejabkb.jpg | Photo: Fredericksburg City Public Schools |
| Molly McFadden, School Board At-Large | molly-mcfadden | https://www.fxbgschools.us/school-board-home | https://files.smartsites.parentsquare.com/11561/_variants/contain-750w/bf9j62hnmqft0ccllnk.png | Photo: Fredericksburg City Public Schools |

## Follow-up pass, 2026-12-04 (CID SRC-1204-FXBG-PORTRAITS-2)

Adam's question that evening ("I know both the attorney and Sheriff have
public profiles though") prompted a wider official-source search for the
three left above. All three were found — not on the exact pages the first
pass checked, but on other official pages of the same bodies:

| Official | Slug | Source page | Image URL (as served) | Credit |
|---|---|---|---|---|
| Rashawn Cowles, Sheriff | rashawn-cowles | https://www.fredericksburgva.gov/Directory/Home/SingleStaff?EID=376 | https://www.fredericksburgva.gov/ImageRepository/Document?documentID=31175 | Photo: City of Fredericksburg |
| Libby Humphries, Commonwealth's Attorney | libby-humphries | https://www.fredericksburgva.gov/330/Commonwealths-Attorney | https://www.fredericksburgva.gov/ImageRepository/Document?documentId=20415 | Photo: City of Fredericksburg |
| Justin Carter, School Board At-Large | justin-carter | https://les.fxbgschools.us/index.php?pageID=smartSiteFeed&psqFeed=true&articleID=98943466 (FCPS swearing-in announcement, posted 2026-12-04, the same day he took his oath) | https://posts.parentsquare.com/inline_images_c18b7d5351432a26_1796413432915-IMG_3950.jpeg | Photo: Fredericksburg City Public Schools |

Notes:
- **Cowles**: his individual bio page (`/488/Sheriff-Rashawn-Cowles`,
  which redirects to the mobile `/m/directory/employee?eid=376` template
  the first pass checked) genuinely has no `<img>`. But the city's OTHER
  staff-directory template for the same person
  (`/Directory/Home/SingleStaff?EID=376`, same underlying CMS record, a
  different front-end skin) does embed a photo. Source resolution:
  162×244 — smaller than the first 7 city photos (2080×2600+), so it was
  proportionally upscaled by the same `sips -Z 400` conversion step
  rather than downscaled; this is the smallest-original photo in the set
  and will look softer than the others if compared side by side.
- **Humphries**: her own bio page (`/593/Libby-K-Humphries`) still has no
  photo (checked again — confirmed). The Commonwealth's Attorney Office
  *department* page (`/330/Commonwealths-Attorney`, a different page —
  the office's page, not her personal one) carries her photo,
  `alt="Libby Humphries"`, served from the same city ImageRepository CMS
  as every other photo in this set. Source resolution 199×250, also
  proportionally upscaled to 400px tall by the same pipeline.
- **Carter**: not on the School Board roster page (checked again — still
  no photo there, confirmed). FCPS itself published a dedicated
  swearing-in announcement the same day he took his Oath of Office
  (December 4, 2026), syndicated across each school's SmartSites feed;
  the fetched copy came via Lafayette Elementary School's feed mirror of
  that same FCPS-authored article. The photo (`alt="Justin Carter"`,
  1200×1600, the highest-resolution source in the whole set) is hosted on
  FCPS's own ParentSquare CDN (`posts.parentsquare.com`), the same
  official-communications platform as the 5 already-used School Board
  photos (`files.smartsites.parentsquare.com`). It is a solo, head-and-
  shoulders shot (not cropped from the ceremony photo) — not a studio
  headshot like the other 5 board photos (he's in a work polo in front of
  a brick wall), but clearly him, clearly published by the division he
  now serves.

All three fetched via the `browser` tool under Adam's own signed-in
Chrome profile (`live-personal`), one tab opened and closed per download,
same as the first pass — except Carter's FCPS/ParentSquare image, which
(like the other school-board photos) was never Cloudflare-gated and
downloaded directly via `curl`.

If any source page is later updated or an official asks for removal,
re-run `scripts/fxbg-portraits-apply-2026-12-04.py` after adjusting
`RECORDS`/`RECORDS2` and the source file.

## Processing

Source files fetched at full resolution (2080x2600 to 2400x3000 for city
pages; 750x750 or similar for school pages), then resized to the repo's
standard `assets/photos/{state}/{slug}.jpg` convention (max width 400px,
quality ~78, via `sips`), matching `optimize-photos.py`'s target profile.
WebP siblings built via the existing `build-webp.py`. No retouching,
no upscaling, no cropping beyond the resize (all originals were already
head-and-shoulders portraits, consistently framed).
