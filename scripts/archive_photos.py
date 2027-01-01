#!/usr/bin/env python3
"""Migrate verified archive records and eligible image bytes without altering originals."""
from pathlib import Path
import concurrent.futures, hashlib, json, re, shutil, urllib.parse, urllib.request, io
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT.parent/'calendar-archive/.sites-checkout/public'
ORIGIN='https://daily-learning-calendar.dicedtuna1.chatgpt.site'
FILES=sorted((ROOT/'data/editions').glob('*.json'))
DEST=ROOT/'assets/photos'; DEST.mkdir(parents=True,exist_ok=True)
ALLOWED={'upload.wikimedia.org','thumb.wikimedia.org','live.staticflickr.com','collectionapi.metmuseum.org','www-ws.gov.taipei','assets.science.nasa.gov','www.archives.gov'}
MAX=12*1024*1024

def eligible(p):
    license=p.get('license',''); u=urllib.parse.urlparse(p.get('url','')); src=urllib.parse.urlparse(p.get('source',''))
    if u.scheme!='https' or u.hostname not in ALLOWED or src.scheme!='https':return False
    if u.hostname in {'upload.wikimedia.org','thumb.wikimedia.org'}:
        return src.hostname=='commons.wikimedia.org' and bool(re.search(r'CC BY|CC0|public domain|Attribution',license,re.I))
    if u.hostname=='live.staticflickr.com':return src.hostname=='www.flickr.com' and bool(re.search(r'CC BY|CC0',license,re.I))
    if u.hostname=='collectionapi.metmuseum.org':return src.hostname in {'www.metmuseum.org','metmuseum.org'} and 'public domain' in license.lower()
    if u.hostname=='www-ws.gov.taipei':return src.hostname=='www.gov.taipei' and '資料開放' in license
    return bool(re.search(r'public domain|NASA image',license,re.I))

def retrieve(task):
    date,kind,id,p=task; local=p.get('local',''); url=p.get('url','')
    key=f'{date}-{kind}-{id}'
    try:
        if p.get('archived') and local.startswith('photos/') and (OLD/local).is_file():
            b=(OLD/local).read_bytes(); method='previously archived local file'
        else:
            if p.get('archived') and local.startswith('/api/photo/'):
                target=ORIGIN+local; method='previously archived site object'
            elif eligible(p):
                target=url; method='verified source with recorded reuse license'
            else:return key, None, 'source link only: reuse not confirmed for independent copy'
            req=urllib.request.Request(target,headers={'User-Agent':'DailyLearningCalendarArchive/1.0 (noncommercial educational archive)'})
            with urllib.request.urlopen(req,timeout=20) as r:
                if not r.headers.get_content_type().startswith('image/'): raise ValueError('non-image response')
                b=r.read(MAX+1)
        if len(b)>MAX:raise ValueError('image exceeds 12 MiB per-file limit')
        with Image.open(io.BytesIO(b)) as im:
            fmt=im.format; im.verify()
        ext={'JPEG':'jpg','PNG':'png','WEBP':'webp','GIF':'gif','TIFF':'tif'}.get(fmt)
        if ext is None: raise ValueError('unsupported image type '+str(fmt))
        checksum=hashlib.sha256(b).hexdigest(); f=DEST/(checksum[:24]+'.'+ext)
        if not f.exists():f.write_bytes(b)
        return key,{'file':str(f.relative_to(ROOT)),'sha256':checksum,'bytes':len(b),'method':method},None
    except Exception as exc:return key,None,str(exc)[:180]

def main():
    jobs=[]
    for f in FILES:
        e=json.loads(f.read_text())
        jobs += [(e['date'],e['kind'],k,p) for k,p in e['photos'].items()]
    out={}
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for i,(key,value,err) in enumerate(ex.map(retrieve,jobs),1):
            out[key]=value or {'error':err}
            if i%20==0: print('Processed',i,'of',len(jobs),flush=True)
    (ROOT/'data/photo-migration.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print('Archived',sum('file' in v for v in out.values()),'of',len(out),'bytes:',sum(v.get('bytes',0) for v in out.values()),flush=True)
if __name__=='__main__':main()
