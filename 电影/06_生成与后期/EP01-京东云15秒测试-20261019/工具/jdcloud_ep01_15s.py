"""One authorized 15-second JD Cloud generation; never stores credentials."""
import argparse, hashlib, importlib.util, json, os, re, shutil, subprocess, time
from pathlib import Path
import requests

ROOT=Path(__file__).resolve().parents[1]
LEGACY=ROOT.parents[1]/'03_资产系统/制作工程/专项方案_角色还原/云端对照_京东云/jdcloud_compare.py'
spec=importlib.util.spec_from_file_location('jdcloud_shared',LEGACY)
shared=importlib.util.module_from_spec(spec)
spec.loader.exec_module(shared)
STATE=ROOT/'任务/EP01_开场15秒_v1.json'
PARAMS=ROOT/'任务/EP01_开场15秒_v1_请求参数.json'
PROMPT=ROOT/'提示词/EP01_开场15秒_v1.txt'
SOURCE=Path('G:/创作/凌晨三点/小说/04-正文存稿/第一卷-最后一单没有收货人/00-卷首+黄金三章/第1-3章-黄金三章.md')
EXPECTED_SOURCE='9e1867751dc7fcc0796f4555d1caa64d997d44f9016de3f911205e9d59a660bf'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def runtime_key():
    key=os.environ.get('JDCLOUD_API_KEY','').strip()
    if key:return key
    # The long current chat has moved the user's credential beyond the old
    # client's last-8-MB window. Read only human messages in this same session.
    with shared.SESSION.open('rb') as stream:
        for line in stream:
            try:obj=json.loads(line)
            except (ValueError,TypeError):continue
            item=obj.get('payload',{});text=''
            if item.get('type')=='message' and item.get('role')=='user':
                text='\n'.join(p.get('text','') for p in item.get('content',[]) if isinstance(p,dict))
            elif item.get('type')=='user_message':text=item.get('message','')
            if '京东云' in text:
                match=re.search(r'api[-_]key\s*[:：]\s*(sk-[A-Za-z0-9_-]+)',text,re.I)
                if match:key=match.group(1)
    if not key:raise RuntimeError('No key found in the current human-supplied session messages; no paid request made.')
    return key
def save(p,data,key):shared.dump(p,data,key)
def load():return json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else {}
def payload():
    prompt=PROMPT.read_text(encoding='utf-8').strip()
    assert 1<=len(prompt)<=7000
    return {'apiId':'467','params':{'model_name':'MiniMax-H3','prompt':prompt,'duration':'15','resolution':'768P','ratio':'16:9'}}
def prepare():
    assert sha(SOURCE)==EXPECTED_SOURCE,'Source changed; re-read before submission.'
    data=payload()
    save(PARAMS,data,'NO_KEY_IN_PREPARE')
    status=load()
    if not status:
        status={'status':'PREPARED_NOT_SUBMITTED','submission_attempted':False,'user_scope':'One 15-second JD Cloud chapter-one opening test requested by human; retain original 3D + SD route','apiId':'467','model':'MiniMax-H3','duration':15,'resolution':'768P','ratio':'16:9','source':str(SOURCE),'source_sha256':sha(SOURCE),'prompt_file':str(PROMPT),'prompt_sha256':sha(PROMPT),'request_file':str(PARAMS),'request_sha256':sha(PARAMS),'input_type':'text only; character reference image not submitted','art_approved':False}
        save(STATE,status,'NO_KEY_IN_PREPARE')
    return status
def submit(key):
    status=prepare()
    if status.get('genTaskId'):
        print(json.dumps({'status':'EXISTING_TASK_REUSED','genTaskId':status['genTaskId']},ensure_ascii=False),flush=True);return
    if status.get('submission_attempted'):
        raise RuntimeError('Already attempted. Inspect saved response and never blindly re-submit.')
    http,probe=shared.call('/joycreator/openApi/queryTasKResult',key,body={'genTaskId':'0'})
    save(ROOT/'日志/鉴权预检.json',{'http':http,'response':probe},key)
    error=probe.get('error') or {}
    if http>=400 or (isinstance(error,dict) and (error.get('code')==19 or 'invalid_api_key' in str(error).lower())):
        raise RuntimeError('Credential preflight failed; no paid task was submitted.')
    status.update({'status':'SUBMIT_ATTEMPTED','submission_attempted':True,'submitted_epoch':time.time()})
    save(STATE,status,key)
    try:
        http,data=shared.call('/joycreator/openApi/submitTask',key,body=payload())
    except Exception:
        status['status']='SUBMISSION_UNCERTAIN_DO_NOT_RESUBMIT'
        save(STATE,status,key)
        raise RuntimeError('Submission response unavailable. Inspect provider tasks before any retry.')
    save(ROOT/'日志/任务提交响应.json',{'http':http,'response':data},key)
    body=shared.unwrap(data) or {}
    task_id=body.get('genTaskId') if isinstance(body,dict) else None
    if task_id:
        status.update({'genTaskId':str(task_id),'status':'SUBMITTED','provider_error':data.get('error')})
    else:
        status.update({'status':'SUBMIT_REJECTED_NO_TASK_ID','error':data.get('error') or body})
    save(STATE,status,key)
    print(json.dumps({k:status.get(k) for k in ['status','genTaskId','error','duration','resolution']},ensure_ascii=False),flush=True)
def poll(key):
    status=load()
    assert status.get('genTaskId'),'No submitted task ID.'
    http,data=shared.call('/joycreator/openApi/queryTasKResult',key,body={'genTaskId':status['genTaskId']})
    save(ROOT/'日志/任务最新状态.json',{'http':http,'response':data},key)
    body=shared.unwrap(data) or {}
    raw=body.get('taskStatus') if isinstance(body,dict) else None
    try: code=int(raw)
    except (ValueError,TypeError):code=None
    status.update({'provider_task_status':code,'last_checked_epoch':time.time()})
    if code==4:
        entries=body.get('taskResults') or []
        if isinstance(entries,dict):entries=[entries]
        row=next((r for r in entries if r.get('url') or r.get('watermarkUrl')),None)
        if not row:raise RuntimeError('Provider reports success without media URL.')
        url=row.get('url') or row['watermarkUrl']
        status.update({'status':'PROVIDER_SUCCEEDED','result_url':url,'watermarked':not bool(row.get('url'))})
        save(STATE,status,key)
        target=ROOT/'输出/EP01_开场15秒_京东云H3_v1.mp4'
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():
            temp=target.with_suffix('.mp4.part')
            with requests.get(url,stream=True,timeout=(20,90)) as r:
                r.raise_for_status()
                with temp.open('wb') as stream:
                    for chunk in r.iter_content(1024*1024):stream.write(chunk)
            temp.replace(target)
        ffprobe=shutil.which('ffprobe')
        assert ffprobe,'ffprobe is required.'
        probe=subprocess.run([ffprobe,'-v','error','-show_entries','format=duration:stream=codec_type,codec_name,width,height,avg_frame_rate,nb_frames','-of','json',str(target)],capture_output=True,text=True,creationflags=0x08000000 if os.name=='nt' else 0)
        assert probe.returncode==0,probe.stderr
        info=json.loads(probe.stdout)
        duration=float(info['format']['duration'])
        status.update({'status':'DOWNLOADED_NOT_ART_REVIEWED','output':str(target),'output_sha256':sha(target),'media_info':info,'duration_matches_request':14.5<=duration<=15.5})
    elif code==2:
        status.update({'status':'PROVIDER_FAILED','provider_error':body.get('error'),'error_details':body.get('errMsg')})
    elif code is None:
        status.update({'status':'QUERY_ERROR','query_error':data.get('error') or body})
    else:status['status']='PROCESSING'
    save(STATE,status,key)
    print(json.dumps({k:status.get(k) for k in ['status','genTaskId','provider_task_status','output','duration_matches_request','provider_error','error_details','query_error']},ensure_ascii=False),flush=True)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['prepare','submit','poll'])
    args=parser.parse_args()
    if args.action=='prepare':
        state=prepare();print(json.dumps({'status':state['status'],'request_file':str(PARAMS)},ensure_ascii=False));return
    key=runtime_key()
    if args.action=='submit':submit(key)
    else:poll(key)
if __name__=='__main__':main()

