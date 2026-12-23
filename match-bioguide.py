import json, re, unicodedata

import scorecard_store

def norm(s):
    if not s: return ''
    s = unicodedata.normalize('NFKD', s).encode('ascii','ignore').decode()
    s = re.sub(r'[^a-z ]', '', s.lower())
    return re.sub(r'\s+', ' ', s).strip()

def last_first(name):
    parts = name.split()
    if not parts: return ('','')
    return (norm(parts[-1]), norm(parts[0]))

cur = json.load(open('/tmp/legislators-current.json'))
hist = json.load(open('/tmp/legislators-historical.json'))
all_leg = cur + hist

# build index: (last, state, district_or_none, chamber) -> bioguide
idx = []
for leg in all_leg:
    bg = leg['id'].get('bioguide')
    if not bg: continue
    names = leg['name']
    last = norm(names.get('last',''))
    first = norm(names.get('first',''))
    nick = norm(names.get('nickname','')) if names.get('nickname') else ''
    for term in leg.get('terms', []):
        idx.append({
            'bg': bg, 'last': last, 'first': first, 'nick': nick,
            'state': term.get('state'), 'district': term.get('district'),
            'type': term.get('type'),  # rep/sen
        })

d = scorecard_store.load('.')
cands = d['candidates']
fed = [c for c in cands if c.get('level') in ('federal','executive')]
missing = [c for c in fed if not c.get('photo') and not (c.get('profile') or {}).get('bioguide')]

matched = []
unmatched = []
for c in missing:
    name = c.get('name','')
    last, first = last_first(name)
    state = c.get('state')
    office = (c.get('office') or '')
    is_senate = 'Senator' in office or 'Senate' in office
    district = c.get('district')
    cands_idx = [r for r in idx if r['last']==last and r['state']==state]
    if not cands_idx:
        unmatched.append(c)
        continue
    # narrow by chamber
    chamber_type = 'sen' if is_senate else 'rep'
    narrowed = [r for r in cands_idx if r['type']==chamber_type]
    if not narrowed:
        narrowed = cands_idx
    # narrow by first name match
    fn = [r for r in narrowed if r['first']==first or r['nick']==first]
    pool = fn if fn else narrowed
    # narrow by district if house
    if not is_senate and district:
        dn = [r for r in pool if r['district']==district]
        if dn: pool = dn
    bgs = set(r['bg'] for r in pool)
    if len(bgs) == 1:
        matched.append((c, list(bgs)[0]))
    else:
        unmatched.append(c)

print('total missing (no bioguide)', len(missing))
print('matched', len(matched))
print('unmatched', len(unmatched))

import collections
print('unmatched by candidacy_status', collections.Counter(c.get('candidacy_status') for c in unmatched))

with open('/tmp/bg-matches.json','w') as f:
    json.dump([{'id': c['id'], 'name': c['name'], 'bioguide': bg} for c,bg in matched], f, indent=2)
with open('/tmp/bg-unmatched.json','w') as f:
    json.dump([{'id': c['id'], 'name': c['name'], 'state': c.get('state'), 'office': c.get('office'), 'candidacy_status': c.get('candidacy_status')} for c in unmatched], f, indent=2)
