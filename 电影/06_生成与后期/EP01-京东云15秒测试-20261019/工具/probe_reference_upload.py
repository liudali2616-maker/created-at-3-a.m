"""One provider-side upload check with the frontend's numeric model-code contract."""
import importlib.util, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('ep01',Path(__file__).with_name('jdcloud_ep01_15s.py'))
client=importlib.util.module_from_spec(spec);spec.loader.exec_module(client)
key=client.runtime_key()
source=ROOT.parents[1]/'03_资产系统/制作工程/专项方案_角色还原/云端对照_京东云/输入/周砚_云端对照首帧.png'
with source.open('rb') as stream:
    http,data=client.shared.call('/joycreator/AIModelApiConsole/uploadMaterials',key,files={'file':('zhouyan_reference.png',stream,'image/png')},data={'sceneCode':'image-to-video','modelCode':'468','spaceId':'0'})
client.save(ROOT/'日志/素材上传_数字模型编号检查.json',{'http':http,'sceneCode':'image-to-video','modelCode':'468','source':str(source),'source_sha256':client.sha(source),'response':data,'generation_submitted':False},key)
print(json.dumps({'http':http,'error':data.get('error'),'upload_result_present':bool(data.get('result')),'generation_submitted':False},ensure_ascii=False),flush=True)

