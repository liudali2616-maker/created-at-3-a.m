from pathlib import Path
import requests,zipfile,hashlib,json,concurrent.futures,struct
OUT=Path(r'E:\AI_Train\VRoid_CC0_Components');OUT.mkdir(parents=True,exist_ok=True)
def fetch(name):
    url='https://opengameart.org/sites/default/files/'+name+'.zip';dst=OUT/(name+'.zip')
    if not dst.exists():
        r=requests.get(url,timeout=(15,90));r.raise_for_status();assert r.content[:2]==b'PK';dst.write_bytes(r.content)
    folder=OUT/name;folder.mkdir(exist_ok=True)
    with zipfile.ZipFile(dst) as z:
        for info in z.infolist():
            dest=(folder/info.filename).resolve();assert dest.is_relative_to(folder.resolve())
            if info.filename.lower().endswith('.vrm') and not dest.exists():z.extract(info,folder)
    records=[]
    for model in folder.rglob('*.vrm'):
        data=model.read_bytes();length,typ=struct.unpack_from('<II',data,12);doc=json.loads(data[20:20+length])
        records.append({'file':str(model),'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'meta':doc.get('extensions',{}).get('VRM',{}).get('meta',{}),'meshes':[{'name':m.get('name'),'primitives':len(m['primitives']),'shapes':m.get('extras',{}).get('targetNames',[])[:12]} for m in doc.get('meshes',[])]})
    return {'archive':str(dst),'source':url,'models':records}
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:records=list(pool.map(fetch,['base_male','hairsample_male']))
report={'records':records,'primary_terms':'https://vroid.pixiv.help/hc/en-us/articles/4402614652569-Do-VRoid-Studio-s-sample-models-come-with-conditions-of-use','mirror':'https://opengameart.org/content/vroid-studio-cc0-models'}
(OUT/'sources.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False,indent=2))
