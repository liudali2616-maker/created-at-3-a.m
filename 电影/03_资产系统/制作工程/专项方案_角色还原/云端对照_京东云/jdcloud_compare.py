"""One authorized 5-second comparison. Keys are read at runtime, never saved."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
import uuid
import requests

ROOT=Path(__file__).resolve().parent
PILOT=ROOT.parent
API='https://model.jdcloud.com'
STATE=ROOT/'任务/对照01_5秒.json'
INPUT=ROOT/'输入/周砚_云端对照首帧.png'
SESSION=Path('C:/Users/29207/.codex/sessions/2026/10/12/rollout-2026-10-12T22-52-13-01a13099-93d0-7f11-ad4e-a6decbd6bd91.jsonl')
PROMPT='以首帧人物为唯一角色，保持脸型、眉眼间距、鼻唇、黑色短碎发、藏青色翻领衬衫和米白圆领内搭一致。固定镜头的胸部以上近景，浅米色纯背景不变，清爽细线手绘动漫质感。0到1秒平静呼吸，视线略偏画面左侧；1到3秒头部缓慢向画面左侧转动约8度，眼神先行，自然眨眼一次；3到4秒眉峰轻微收紧，像克制地追问，嘴唇小幅张开再闭合一次；4到5秒停住视线。动作幅度小，肩颈连贯，保持成人清瘦体型、同一发型和衣领。不切镜，不换衣服，不添加物体、花纹、胡须或文字。'

def get_key(allow_session=False):
    key=os.environ.get('JDCLOUD_API_KEY','').strip()
    if key:return key
    if allow_session:
        with SESSION.open('rb') as stream:
            stream.seek(max(0,SESSION.stat().st_size-8*1024*1024))
            for line in stream:
                try:obj=json.loads(line)
                except Exception:continue
                item=obj.get('payload',{});text=''
                if item.get('type')=='message' and item.get('role')=='user':text='\n'.join(p.get('text','') for p in item.get('content',[]) if isinstance(p,dict))
                elif item.get('type')=='user_message':text=item.get('message','')
                if '京东云' in text:
                    match=re.search(r'api[-_]key\s*[:：]\s*(sk-[A-Za-z0-9_-]+)',text,re.I)
                    if match:key=match.group(1)
    if not key:raise RuntimeError('JDCLOUD_API_KEY is missing. No credential was printed or saved.')
    return key

def redact(value,key):
    if isinstance(value,dict):return {k:('[REDACTED]' if k.lower() in ['authorization','api_key','apikey','token','access_token'] else redact(v,key)) for k,v in value.items()}
    if isinstance(value,list):return [redact(v,key) for v in value]
    return value.replace(key,'[REDACTED]') if isinstance(value,str) else value

def dump(path,data,key):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(redact(data,key),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def unwrap(data):
    value=data.get('result',{})
    return value.get('result',value) if isinstance(value,dict) else value

def call(path,key,body=None,files=None,data=None):
    headers={'Authorization':'Bearer '+key,'x-jdcloud-request-id':str(uuid.uuid4())}
    if files is None:headers['Content-Type']='application/json'
    response=requests.post(API+path,headers=headers,json=body,files=files,data=data,timeout=(20,120))
    try:result=response.json()
    except Exception:raise RuntimeError(f'HTTP {response.status_code}, non-JSON response; submission must not be retried blindly.')
    return response.status_code,result

def submit_once(key,image_url=None):
    state=json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else {}
    if state.get('genTaskId'):
        print(json.dumps({'status':'EXISTING_TASK_REUSED','genTaskId':state['genTaskId']},ensure_ascii=False),flush=True)
        return state
    if state.get('submission_attempted'):raise RuntimeError('Submission already attempted; inspect recorded response before any new paid request.')
    source=PILOT/'验证输出/静帧02_保真与姿态/输入_原画保真底图.png'
    INPUT.parent.mkdir(parents=True,exist_ok=True)
    if not INPUT.exists():shutil.copy2(source,INPUT)
    assert sha(INPUT)==sha(source)
    state.pop('authorization',None)
    state.update({'user_scope':'user authorized exactly one 5-second cloud comparison; main 3D+SD route unchanged','apiId':'468','model_name':'MiniMax-H3','duration':'5','resolution':'768P','input':str(INPUT),'input_sha256':sha(INPUT),'prompt':PROMPT,'status':'PREPARING','submission_attempted':False})
    if image_url:
        from urllib.parse import urlparse
        from PIL import Image
        import io
        assert urlparse(image_url).scheme=='https','Use a public HTTPS image URL.'
        with requests.get(image_url,stream=True,timeout=(20,60)) as response:
            response.raise_for_status()
            content=bytearray()
            for chunk in response.iter_content(256*1024):
                content.extend(chunk)
                assert len(content)<=30*1024*1024,'Image exceeds 30 MB.'
        check=Image.open(io.BytesIO(content))
        assert 256<=check.width<=5760 and 256<=check.height<=5760
        assert .4<=check.width/check.height<=2.5
        state.update({'image_url':image_url,'remote_image_sha256':hashlib.sha256(content).hexdigest(),'remote_image_size':[check.width,check.height]})
    dump(STATE,state,key)
    if not state.get('image_url'):
        with INPUT.open('rb') as stream:
            status,result=call('/joycreator/AIModelApiConsole/uploadMaterials',key,files={'file':('zhouyan_reference.png',stream,'image/png')},data={'sceneCode':'image-to-video','modelCode':'MiniMax-H3','spaceId':'0'})
        dump(ROOT/'日志/图片上传响应.json',{'http_status':status,'response':result},key)
        if status>=400 or result.get('error'):
            state.update({'status':'WAITING_PUBLIC_REFERENCE_URL','upload_error':result.get('error'),'submission_attempted':False})
            dump(STATE,state,key)
            raise RuntimeError('Provider image upload failed: '+json.dumps(redact(result,key),ensure_ascii=False)[:800])
        body=unwrap(result)
        # Current website uses a small upload-result normalizer; inspect exact
        # response if no usable provider URL is returned.
        def urls(value):
            if isinstance(value,str) and value.startswith('https://'):return [value]
            if isinstance(value,dict):
                preferred=[]
                for field in ['url','fileUrl','originUrl','sourceUrl','vender','venderUrl']:
                    if field in value:preferred+=urls(value[field])
                return preferred or [u for v in value.values() for u in urls(v)]
            if isinstance(value,list):return [u for v in value for u in urls(v)]
            return []
        candidates=urls(body)
        if not candidates:raise RuntimeError('Upload returned no HTTPS URL; exact response saved without credentials.')
        state['image_url']=candidates[0]
        dump(STATE,state,key)
    payload={'apiId':'468','params':{'image':state['image_url'],'model_name':'MiniMax-H3','prompt':PROMPT,'duration':'5','resolution':'768P'}}
    dump(ROOT/'任务/对照01_请求参数.json',payload,key)
    state.update({'submission_attempted':True,'status':'SUBMIT_ATTEMPTED','submitted_at_epoch':time.time()})
    dump(STATE,state,key)
    status,result=call('/joycreator/openApi/submitTask',key,body=payload)
    dump(ROOT/'日志/任务提交响应.json',{'http_status':status,'response':result},key)
    body=unwrap(result) or {}
    task=body.get('genTaskId') if isinstance(body,dict) else None
    if task:
        state.update({'genTaskId':str(task),'status':'SUBMITTED'})
        dump(STATE,state,key)
        print(json.dumps({'status':'SUBMITTED','genTaskId':state['genTaskId'],'duration':5,'resolution':'768P'},ensure_ascii=False),flush=True)
        return state
    state.update({'status':'SUBMIT_FAILED_NO_CONFIRMED_TASK','error':result.get('error') or body})
    dump(STATE,state,key)
    raise RuntimeError('No task ID returned; response saved. No automatic re-submission.')

def poll_once(key):
    state=json.loads(STATE.read_text(encoding='utf-8'))
    assert state.get('genTaskId')
    status,result=call('/joycreator/openApi/queryTasKResult',key,body={'genTaskId':state['genTaskId']})
    dump(ROOT/'日志/任务最新状态.json',{'http_status':status,'response':result},key)
    body=unwrap(result) or {}
    task_status=body.get('taskStatus') if isinstance(body,dict) else None
    state.update({'provider_task_status':task_status,'last_checked_epoch':time.time()})
    if task_status==4:
        entries=body.get('taskResults') or []
        chosen=next((row for row in entries if row.get('url') or row.get('watermarkUrl')),None)
        if not chosen:raise RuntimeError('Task reports success but has no result media URL.')
        url=chosen.get('url') or chosen['watermarkUrl']
        target=ROOT/'输出/周砚_京东云H3_5秒对照.mp4'
        target.parent.mkdir(exist_ok=True)
        if not target.exists():
            temp=target.with_suffix('.mp4.part')
            with requests.get(url,stream=True,timeout=(20,90)) as response:
                response.raise_for_status()
                with temp.open('wb') as stream:
                    for chunk in response.iter_content(1024*1024):stream.write(chunk)
            temp.replace(target)
        ffprobe=shutil.which('ffprobe')
        assert ffprobe,'ffprobe is needed to validate the downloaded comparison.'
        probe=subprocess.run([ffprobe,'-v','error','-show_entries','format=duration:stream=codec_type,codec_name,width,height,r_frame_rate','-of','json',str(target)],capture_output=True,text=True,creationflags=0x08000000 if os.name=='nt' else 0)
        assert probe.returncode==0,probe.stderr
        state.update({'status':'DOWNLOADED_NOT_REVIEWED','output':str(target),'output_sha256':sha(target),'watermarked':not bool(chosen.get('url')),'media_info':json.loads(probe.stdout)})
    elif task_status==2:state.update({'status':'PROVIDER_FAILED','provider_error':body.get('error'),'error_details':body.get('errMsg')})
    else:state['status']='PROCESSING'
    dump(STATE,state,key)
    print(json.dumps({k:state.get(k) for k in ['status','genTaskId','provider_task_status','output','provider_error','error_details']},ensure_ascii=False),flush=True)
    return state

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['submit','poll'])
    parser.add_argument('--current-session-key',action='store_true',help='One-off: use the key supplied by the human in this current chat; never save it.')
    parser.add_argument('--image-url',help='Public HTTPS image URL required by H3; validated before submitting the one authorized task.')
    args=parser.parse_args()
    key=get_key(args.current_session_key)
    if args.action=='submit':submit_once(key,args.image_url)
    else:poll_once(key)

if __name__=='__main__':main()
