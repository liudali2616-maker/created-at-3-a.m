"""Read-only official metadata refresh for the authorized JD Cloud test."""
import concurrent.futures, hashlib, json, re
from pathlib import Path
import requests
ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / '接口资料'
DOC.mkdir(parents=True, exist_ok=True)
def fetch(name):
    url = 'https://docs.jdcloud.com/cn/lingjing/' + name
    r = requests.get(url, timeout=(15,45))
    r.raise_for_status()
    (DOC / (name + '_live.html')).write_text(r.text, encoding='utf-8')
    strings=[]
    for m in re.finditer(r'"(?:[^"\\]|\\.)*"', r.text):
        try: s=json.loads(m.group())
        except (ValueError, TypeError): continue
        if 'MiniMax-H3' in s and ('duration' in s or 'submitTask' in s):
            strings.append(s)
    if strings:
        text=max(strings,key=len).replace('\\n','\n')
        (DOC / (name + '_官方原文.md')).write_text(text,encoding='utf-8')
        return {'url':url,'chars':len(text),'content':text}
    return {'url':url,'status':r.status_code,'markdown_found':False}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
    futures=[ex.submit(fetch,n) for n in ['hailuottv','hailuoptv']]
    for f in futures:
        try: print(json.dumps(f.result(),ensure_ascii=False),flush=True)
        except Exception as e: print(json.dumps({'error':str(e)},ensure_ascii=False),flush=True)
for api_id in ['467']:
    r=requests.post('https://model.jdcloud.com/joycreator/AIModelApiConsole/getByApiId',json={'apiId':api_id},timeout=(15,45))
    data=r.json()
    (DOC/('API'+api_id+'_官方元数据.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    body=data.get('result',{})
    if isinstance(body,dict): body=body.get('result',body)
    print(json.dumps({'apiId':api_id,'http':r.status_code,'error':data.get('error'),'detail':body},ensure_ascii=False),flush=True)

