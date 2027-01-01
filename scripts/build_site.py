#!/usr/bin/env python3
"""Generate a standalone static archive using the existing calendar layout."""
from pathlib import Path
import copy, json, re, hashlib
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'source/original-calendar.html'
RAW=ROOT/'archive/editions'
DATA=ROOT/'data/editions'; DATA.mkdir(exist_ok=True,parents=True)
manifest_path=ROOT/'data/photo-migration.json'
photos_manifest=json.loads(manifest_path.read_text()) if manifest_path.exists() else {}

def dump(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
def js(x):return json.dumps(x,ensure_ascii=False,separators=(',',':')).replace('</','<\\/').replace('\u2028','\\u2028').replace('\u2029','\\u2029')

def confirmed_license(p):
    return bool(re.search(r'CC BY|CC0|public domain|NASA image|政府資料開放|網站資料開放|Attribution',p.get('license',''),re.I))

def build():
    index=[]; allreports={}; allphotos={}; local_count=0; external_count=0; link_count=0
    for f in sorted(RAW.glob('*.json')):
        origin=json.loads(f.read_text()); ed=copy.deepcopy(origin); date=ed['date']; kind=ed['kind']
        for pid,p in ed['photos'].items():
            key=f'{date}-{kind}-{pid}'; asset=photos_manifest.get(key,{})
            if asset.get('source_url') and asset['source_url']!=p.get('url'): asset={}
            local=p.get('local',''); p['original_local']=local; p['original_archived']=p.get('archived',False)
            if asset.get('error','').startswith('source link only:'):
                p['local']='';p['archived']=False;p['linkOnly']=True;link_count+=1
            elif asset.get('file') and (ROOT/asset['file']).is_file():
                p['local']=asset['file'];p['archived']=True;local_count+=1
                if asset.get('localVariant'): p['localVariant']=asset['localVariant']
            elif local.startswith('assets/photos/') and (ROOT/local).is_file() and confirmed_license(p):
                p['local']=local;p['archived']=True;local_count+=1
            elif asset.get('external') is True and asset.get('source_url')==p.get('url') and asset.get('license')==p.get('license') and p.get('url','').startswith('https://'):
                p['local']=p['url'];p['archived']=False;external_count+=1
            elif confirmed_license(p) and p.get('url','').startswith('https://'):
                p['local']=p['url'];p['archived']=False;external_count+=1
            else:
                p['local']='';p['archived']=False;p['linkOnly']=True;link_count+=1
        dump(DATA/f.name,ed)
        index.append({'date':date,'kind':kind,'updated_at':ed['updated_at'],'file':f'data/editions/{f.name}'})
        allreports.setdefault(date,{})[kind]=ed['report'];allphotos.update(ed['photos'])
    # Embed the latest edition for a fast initial display; all other records are lazy-loaded from the public static index.
    index.sort(key=lambda x:(x['date'],x['kind']),reverse=True)
    dump(ROOT/'data/index.json',{'editions':index,'photoCount':len(allphotos),'localPhotoCount':local_count,'externalPhotoCount':external_count,'sourceOnlyPhotoCount':link_count})
    latest_date=index[0]['date']; seed={latest_date:allreports[latest_date]}; seedphotos={pid:p for row in index if row['date']==latest_date for pid,p in json.loads((ROOT/row['file']).read_text())['photos'].items()}
    html=SOURCE.read_text(encoding='utf-8'); a=html.index('const reportSeed=');b=html.index('const T=',a)
    html=html[:a]+'const reportSeed='+js(seed)+', photoData='+js(seedphotos)+';\n'+html[b:]
    html=html.replace('fetch("/api/edition?date="+encodeURIComponent(d)+"&kind="+encodeURIComponent(k),{cache:"no-store"})','fetch("data/editions/"+encodeURIComponent(d)+"-"+encodeURIComponent(k)+".json",{cache:"no-store"})')
    html=html.replace('fetch("/api/editions",{cache:"no-store"})','fetch("data/index.json",{cache:"no-store"})')
    html=html.replace('T("已連線至公開報刊紀錄庫","Connected to public edition archive","公開記録庫に接続済み")','T("已連線至獨立報刊紀錄庫","Connected to independent edition archive","独立した公開記録庫に接続済み")')
    html=html.replace('let url=p.local||p.url;', 'let url=p.linkOnly?"":(p.local||p.url);')
    html=html.replace('let blob=new Blob([JSON.stringify({version:4,records:reports,lang},null,2)]','let blob=new Blob([JSON.stringify({version:5,records:reports,photos:photoData,lang},null,2)]')
    html=html.replace('txt(labels.missing)', 'txt(p.linkOnly?T("此照片的重用授權尚未確認，請參閱原始來源。","Image reuse rights could not be confirmed; see the original source.","画像の再利用許諾が未確認です。原典をご覧ください。"):labels.missing)',1)
    html=html.replace('(p.archived===false?', '(!p.linkOnly&&p.archived===false?',1)
    # JSON export must carry the entire archive rather than only the dates visited by a reader.
    html=html.replace('$("export").onclick=()=>{let blob=', '''$("export").onclick=async()=>{try{await refreshIndex();const saved=Array.from(remoteIndex.keys());for(let key of saved){const [d,k]=key.split("|");if(loaded.get(key)===remoteIndex.get(key))continue;const res=await fetch("data/editions/"+encodeURIComponent(d)+"-"+encodeURIComponent(k)+".json",{cache:"no-store"});if(!res.ok)throw Error("Incomplete archive");const ed=await res.json();applyEdition(d,k,ed);loaded.set(key,remoteIndex.get(key))}}catch{$("status").textContent=t(T("無法完成全部報刊匯出；請重試。","Full archive export failed; please retry.","全記録のエクスポートに失敗しました。"));return}let blob=''')
    html=html.replace('mergeRecords(obj);save();render();$("status")','mergeRecords(obj);if(obj.photos&&typeof obj.photos==="object")for(const [id,p] of Object.entries(obj.photos)){if(!authoritativePhotoIds.has(id)&&!photoData[id]&&p&&typeof p==="object")photoData[id]=p}save();render();$("status")')
    html=html.replace('const key="daily-learning-journal-rebuilt-v1"','const key="daily-learning-journal-independent-v1"')
    # Validate the two API references were actually replaced.
    assert 'fetch("/api/' not in html and 'data/index.json' in html and 'data/editions/' in html
    (ROOT/'index.html').write_text(html,encoding='utf-8')
    print(f'Built {len(index)} editions; {len(allphotos)} photo records: {local_count} local, {external_count} external, {link_count} links only')
if __name__=='__main__':build()
