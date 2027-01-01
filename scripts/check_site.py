#!/usr/bin/env python3
from pathlib import Path
import hashlib, json, re
R=Path(__file__).resolve().parents[1]
i=json.loads((R/'data/index.json').read_text()); editions=i['editions']; known=set(); total=0;photos=0;local=0;external=0;link_only=0
for row in editions:
    p=R/row['file']; e=json.loads(p.read_text()); original=json.loads((R/'archive/editions'/p.name).read_text()); k=(e['date'],e['kind'])
    assert k not in known and k==(row['date'],row['kind']), k;known.add(k)
    assert e['report']==original['report'], f'Content changed: {k}'
    report=e['report']; assert report['sections'] and report['kind']==e['kind'] and report['date']==e['date']
    for sec in report['sections']:
        assert len(sec['title'])==3
        for a in sec['items']:
            assert len(a['title'])==3 and a['paragraphs'] and all(isinstance(x,list) and len(x)==3 for x in a['paragraphs']), a['id']
            assert all(s['url'].startswith(('http://','https://')) for s in a['sources']),a['id'];total+=1
    assert set(e['photos'])==set(original['photos'])
    for pid,p in e['photos'].items():
        assert p['caption']==original['photos'][pid]['caption'] and p['source']==original['photos'][pid]['source'] and p['license']==original['photos'][pid]['license'] and p['credit']==original['photos'][pid]['credit'];photos+=1
        if p.get('archived'):
            assert p['local'].startswith('assets/photos/') and (R/p['local']).is_file(),pid;local+=1
        elif p.get('linkOnly'):link_only+=1
        else:assert p['local'].startswith('https://'),pid;external+=1
assert sorted(x.name for x in (R/'archive/editions').glob('*.json'))==sorted(Path(x['file']).name for x in editions)
assert photos==i['photoCount'] and local==i['localPhotoCount'] and external==i['externalPhotoCount'] and link_only==i['sourceOnlyPhotoCount']
html=(R/'index.html').read_text();assert 'fetch("/api/' not in html and 'function bedtime(' in html and 'function quiz(' in html and 'data/index.json' in html and 'data/editions/' in html and 'data-lang="2"' in html
assert (R/'AGENTS.md').exists()
print(f'PASS: {len(editions)} editions; {total} articles; {photos} photo records; {local} archived, {external} external, {link_only} link-only.')
