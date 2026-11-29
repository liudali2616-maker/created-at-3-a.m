"""Compute reference features once, without loading CLIP into the SD server."""
import ast
import gc
import hashlib
import json
from pathlib import Path
import time

import cv2
import numpy as np
import requests
import torch
from PIL import Image
from safetensors import safe_open
from transformers import CLIPImageProcessor, CLIPVisionConfig, CLIPVisionModelWithProjection

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '验证输出/静帧02_保真与姿态'
SD = Path('E:/AI_Train/sd-webui-aki-v4')
weight = Path('E:/AI_Train/IPAdapter_Reference/clip_h_official.safetensors')
image_path = OUT / '输入_原画保真底图.png'
assert weight.exists() and weight.stat().st_size == 2528373448
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(8*1024*1024),b''):h.update(block)
    return h.hexdigest()
assert sha(weight) == '6ca9667da1ca9e0b0f75e46bb030f7e011f44f86cbfb8d5a36590fcd7507b030'
api='http://127.0.0.1:7860'
progress=requests.get(api+'/sdapi/v1/progress',timeout=15).json()
assert progress.get('state',{}).get('job_count',0)==0, 'Wait for active SD job.'
requests.post(api+'/sdapi/v1/unload-checkpoint',timeout=60).raise_for_status()
print(json.dumps({'status':'SD_MODEL_UNLOADED_FOR_REFERENCE_EXTRACTION'},ensure_ascii=False),flush=True)
torch.set_num_threads(2)
torch.set_default_dtype(torch.float16)
tree=ast.parse((SD/'extensions/sd-webui-controlnet/annotator/clipvision/__init__.py').read_text(encoding='utf-8'))
config_data=next(ast.literal_eval(node.value) for node in tree.body if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='config_clip_h' for t in node.targets))
config=CLIPVisionConfig(**config_data)
start=time.monotonic()
with torch.device('meta'):
    model=CLIPVisionModelWithProjection(config)
state={}
with safe_open(str(weight),framework='pt',device='cpu') as stream:
    for key in stream.keys():
        tensor=stream.get_tensor(key)
        state[key]=tensor.half() if tensor.is_floating_point() else tensor
missing=model.load_state_dict(state,strict=False,assign=True)
del state
# This non-persistent buffer is intentionally absent in some weight exports.
model.vision_model.embeddings.position_ids=torch.arange(model.vision_model.embeddings.num_positions,dtype=torch.long).expand((1,-1))
assert not list(missing.unexpected_keys), missing
assert all(not p.is_meta for p in model.parameters())
model=model.to('cuda').eval()
processor=CLIPImageProcessor(crop_size=224,do_center_crop=True,do_convert_rgb=True,do_normalize=True,do_resize=True,image_mean=[.48145466,.4578275,.40821073],image_std=[.26862954,.26130258,.27577711],resample=3,size=224)
# Match installed ControlNet's preprocessing: resize whole input to 224 first.
rgb=cv2.resize(np.asarray(Image.open(image_path).convert('RGB')),(224,224),interpolation=cv2.INTER_AREA)
inputs=processor(images=rgb,return_tensors='pt')['pixel_values'].to(device='cuda',dtype=torch.float16)
with torch.inference_mode():
    result=model(inputs,output_hidden_states=True)
cached={}
for key,value in result.items():
    if isinstance(value,torch.Tensor):cached[key]=value.float().cpu()
    elif isinstance(value,(list,tuple)):cached[key]=[v.float().cpu() for v in value]
target=OUT/'原画_CLIP特征.pt'
torch.save(cached,target)
report={'status':'REFERENCE_FEATURES_CACHED','source_image':str(image_path),'source_image_sha256':sha(image_path),'clip_weight':str(weight),'clip_weight_sha256':sha(weight),'embedding':str(target),'embedding_sha256':sha(target),'precision':'fp16 GPU inference; cached tensors float32 CPU to match installed ControlNet output','hidden_state_count':len(cached['hidden_states']),'penultimate_shape':list(cached['hidden_states'][-2].shape),'missing_keys':list(missing.missing_keys),'elapsed_seconds':round(time.monotonic()-start,2),'torch':torch.__version__,'full_clip_in_sd_server':False}
(ROOT/'日志/原画特征缓存.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
del result,model,inputs,cached
gc.collect()
torch.cuda.empty_cache()
torch.set_default_dtype(torch.float32)
requests.post(api+'/sdapi/v1/reload-checkpoint',timeout=240).raise_for_status()
print(json.dumps(report,ensure_ascii=False),flush=True)
