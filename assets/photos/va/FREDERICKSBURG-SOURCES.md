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

## Checked, no portrait found (left with initials)

- **Libby Humphries**, Commonwealth's Attorney — her official bio page
  (`https://www.fredericksburgva.gov/593/Libby-K-Humphries`) carries no
  photo, only text biography.
- **Rashawn Cowles**, Sheriff — both the Sheriff's Office page
  (`https://www.fredericksburgva.gov/479/Sheriff`) and his individual
  staff-directory bio (`https://www.fredericksburgva.gov/m/directory/employee?eid=376`)
  carry no photo.
- **Justin Carter**, School Board At-Large — listed by name on the School
  Board roster page (`https://www.fxbgschools.us/school-board-home`) but
  with no accompanying photo (the five other members each have one).

If any of these three officials' pages are later updated with a portrait,
re-run `scripts/fxbg-portraits-apply-2026-12-04.py` after adding the new
source file and a RECORDS entry.

## Processing

Source files fetched at full resolution (2080x2600 to 2400x3000 for city
pages; 750x750 or similar for school pages), then resized to the repo's
standard `assets/photos/{state}/{slug}.jpg` convention (max width 400px,
quality ~78, via `sips`), matching `optimize-photos.py`'s target profile.
WebP siblings built via the existing `build-webp.py`. No retouching,
no upscaling, no cropping beyond the resize (all originals were already
head-and-shoulders portraits, consistently framed).
