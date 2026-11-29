"""Resume public pinned weights in validated ranges; no model code is executed."""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import shutil
import threading
import time
import requests

ROOT = Path(__file__).resolve().parents[1]
CACHE = Path('E:/AI_Train/IPAdapter_Reference')
CACHE.mkdir(exist_ok=True)
CHUNK = 4 * 1024 * 1024
FILES = [
    {'repo':'h94/IP-Adapter','revision':'018e402774aeeddd60609b4ecdb7e298259dc729','source':'models/ip-adapter-plus_sd15.safetensors','target':'E:/AI_Train/sd-webui-aki-v4/models/ControlNet/ip-adapter-plus_sd15.safetensors','size':98183288,'sha256':'a1c250be40455cc61a43da1201ec3f1edaea71214865fb47f57927e06cbe4996'},
    {'repo':'Comfy-Org/CLIP-ViT-H-14-laion2B-s32B-b79K_repackaged','revision':'bec38de9a78794e1a992b775f94756b6cf9f2a61','source':'split_files/clip_vision/CLIP-ViT-H-14-laion2B-s32B-b79K.safetensors','target':'E:/AI_Train/IPAdapter_Reference/clip_h_official.safetensors','size':2528373448,'sha256':'6ca9667da1ca9e0b0f75e46bb030f7e011f44f86cbfb8d5a36590fcd7507b030'},
]
LOG = ROOT / '日志/IPAdapter下载_分段.json'
data = {'status':'RUNNING','connections':8,'chunk_bytes':CHUNK,'note':'CLIP weight SHA matches the original h94/IP-Adapter file exactly. First single-stream transfer ended short; prefix preserved and reused.','files':[]}
def save():
    LOG.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda:stream.read(8*1024*1024),b''):
            h.update(chunk)
    return h.hexdigest()
for spec in FILES:
    record=dict(spec,status='DOWNLOADING')
    data['files'].append(record)
    target=Path(spec['target'])
    if target.exists():
        assert target.stat().st_size==spec['size'] and sha(target)==spec['sha256']
        record['status']='VERIFIED';save();continue
    parts=CACHE/(target.stem+'_ranges')
    parts.mkdir(exist_ok=True)
    count=(spec['size']+CHUNK-1)//CHUNK
    prefix=target.with_suffix(target.suffix+'.part')
    if prefix.exists():
        with prefix.open('rb') as stream:
            for index in range(prefix.stat().st_size//CHUNK):
                part=parts/f'{index:05d}.bin'
                block=stream.read(CHUNK)
                if not part.exists():part.write_bytes(block)
    assert shutil.disk_usage(target.parent).free > spec['size']+1024**3
    def fetch(index):
        begin=index*CHUNK
        end=min(begin+CHUNK,spec['size'])-1
        expected=end-begin+1
        part=parts/f'{index:05d}.bin'
        if part.exists() and part.stat().st_size==expected:return index,expected
        temp=parts/f'{index:05d}.tmp'
        for attempt in range(4):
            try:
                url=f'https://huggingface.co/{spec["repo"]}/resolve/{spec["revision"]}/{spec["source"]}?download=true&range_chunk={index}&try={attempt}'
                with requests.get(url,headers={'Range':f'bytes={begin}-{end}'},stream=True,timeout=(20,40)) as response:
                    response.raise_for_status()
                    assert response.status_code==206, response.status_code
                    assert response.headers.get('Content-Range','').startswith(f'bytes {begin}-{end}/'), response.headers.get('Content-Range')
                    length=0
                    with temp.open('wb') as stream:
                        for block in response.iter_content(256*1024):
                            stream.write(block);length+=len(block)
                    assert length==expected,(index,length,expected)
                temp.replace(part)
                return index,expected
            except Exception:
                if attempt==3:raise
                time.sleep(1+attempt)
    start=time.monotonic()
    completed=0
    try:
        print(json.dumps({'status':'RANGE_DOWNLOAD_START','file':target.name,'parts':count},ensure_ascii=False),flush=True)
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
            jobs=[executor.submit(fetch,index) for index in range(count)]
            last=0
            for job in concurrent.futures.as_completed(jobs):
                _,size=job.result();completed+=size
                elapsed=time.monotonic()-start
                if elapsed-last>5 or completed==spec['size']:
                    last=elapsed
                    record.update({'bytes':completed,'percent':round(completed/spec['size']*100,1),'elapsed_seconds':round(elapsed,1)})
                    save();print(json.dumps({k:record[k] for k in ['source','percent','bytes','elapsed_seconds']},ensure_ascii=False),flush=True)
        assembled=target.with_suffix(target.suffix+'.assembled')
        with assembled.open('wb') as stream:
            for index in range(count):
                with (parts/f'{index:05d}.bin').open('rb') as part:
                    shutil.copyfileobj(part,stream)
        assert assembled.stat().st_size==spec['size']
        actual=sha(assembled)
        assert actual==spec['sha256'],actual
        assembled.replace(target)
        record.update({'status':'VERIFIED','bytes':spec['size'],'percent':100,'actual_sha256':actual})
        save()
    except Exception as exc:
        record.update({'status':'FAILED_PARTIAL_PRESERVED','error':str(exc)})
        data['status']='FAILED_PARTIAL_PRESERVED';save();raise
data['status']='VERIFIED';save()
print(json.dumps({'status':'ALL_PINNED_WEIGHTS_VERIFIED'},ensure_ascii=False),flush=True)
