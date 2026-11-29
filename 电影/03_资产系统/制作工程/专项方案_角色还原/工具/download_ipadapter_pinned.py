"""Download only the two required official pinned weights, with SHA-256 checks."""
import hashlib
import json
import shutil
import time
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]
SD = Path('E:/AI_Train/sd-webui-aki-v4')
CACHE = Path('E:/AI_Train/IPAdapter_Reference')
CACHE.mkdir(exist_ok=True)
REVISION = '018e402774aeeddd60609b4ecdb7e298259dc729'
FILES = [
    ('models/ip-adapter-plus_sd15.safetensors', SD / 'models/ControlNet/ip-adapter-plus_sd15.safetensors', 98183288, 'a1c250be40455cc61a43da1201ec3f1edaea71214865fb47f57927e06cbe4996'),
    ('models/image_encoder/model.safetensors', CACHE / 'clip_h_official.safetensors', 2528373448, '6ca9667da1ca9e0b0f75e46bb030f7e011f44f86cbfb8d5a36590fcd7507b030'),
]
LOG = ROOT / '日志/IPAdapter下载.json'
data = {'source': 'https://huggingface.co/h94/IP-Adapter', 'official_code': 'https://github.com/tencent-ailab/IP-Adapter', 'revision': REVISION, 'status': 'RUNNING', 'files': []}
def save():
    LOG.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()
save()
for source, target, size, digest in FILES:
    record = {'source_path': source, 'target': str(target), 'expected_size': size, 'expected_sha256': digest, 'status': 'DOWNLOADING'}
    data['files'].append(record)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        assert target.stat().st_size == size and sha(target) == digest, f'Existing mismatched target preserved: {target}'
        record['status'] = 'ALREADY_VERIFIED'
        save()
        continue
    part = target.with_suffix(target.suffix + '.part')
    offset = part.stat().st_size if part.exists() else 0
    assert shutil.disk_usage(target.parent).free > size - offset + 1024**3
    headers = {'Range': f'bytes={offset}-'} if offset else {}
    url = f'https://huggingface.co/h94/IP-Adapter/resolve/{REVISION}/{source}?download=true'
    start = time.monotonic()
    last = 0.0
    with requests.get(url, headers=headers, stream=True, timeout=(30, 120)) as response:
        response.raise_for_status()
        if offset and response.status_code != 206:
            raise RuntimeError('Server did not accept resume; partial file preserved.')
        with part.open('ab' if offset else 'wb') as stream:
            for chunk in response.iter_content(chunk_size=2 * 1024 * 1024):
                if not chunk:
                    continue
                stream.write(chunk)
                offset += len(chunk)
                elapsed = time.monotonic() - start
                if elapsed - last > 5:
                    last = elapsed
                    record.update({'bytes': offset, 'percent': round(offset / size * 100, 1), 'elapsed_seconds': round(elapsed, 1)})
                    save()
                    print(json.dumps(record, ensure_ascii=False), flush=True)
    assert part.stat().st_size == size
    actual = sha(part)
    assert actual == digest, actual
    part.replace(target)
    record.update({'status': 'VERIFIED', 'sha256': actual, 'bytes': size, 'percent': 100, 'elapsed_seconds': round(time.monotonic() - start, 1)})
    save()
    print(json.dumps(record, ensure_ascii=False), flush=True)
data['status'] = 'VERIFIED'
save()
print(json.dumps({'status': data['status'], 'files': len(FILES)}, ensure_ascii=False), flush=True)
