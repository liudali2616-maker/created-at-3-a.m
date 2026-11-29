from pathlib import Path
import struct,json
ROOT=Path(r'E:\AI_Train\VRoid_CC0_Components')
for model in ROOT.rglob('*.vrm'):
 data=model.read_bytes();n,typ=struct.unpack_from('<II',data,12);doc=json.loads(data[20:20+n]);binary=data[28+n:]
 meta=doc['extensions']['VRM']['meta'];ti=meta.get('texture');image=doc['images'][doc['textures'][ti]['source']];v=doc['bufferViews'][image['bufferView']]
 (model.parent/'thumbnail.png').write_bytes(binary[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']])
 (model.parent/'model.json').write_text(json.dumps(doc,ensure_ascii=False),encoding='utf-8')
 print(model.name,[(m.get('name'),list(m['primitives'][0].keys()),len(m['primitives'][0].get('targets',[]))) for m in doc['meshes']],meta.get('licenseName'))
