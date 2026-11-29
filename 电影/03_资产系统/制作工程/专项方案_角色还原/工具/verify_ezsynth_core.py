"""Tiny CPU-only core smoke test, not an animation or quality validation."""
import os
os.environ['OMP_NUM_THREADS'] = '2'
os.environ['OPENBLAS_NUM_THREADS'] = '2'
import hashlib
import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
REPO = Path('E:/AI_Train/Ezsynth')
DLL = REPO / 'ezsynth/utils/ebsynth.dll'
expected = 'e3cfad210d445fcbfa6c7dcd2f9bdaaf36d550746c108c79a94d2d1ecce41369'
actual = hashlib.sha256(DLL.read_bytes()).hexdigest()
assert actual == expected
status = {'repo': str(REPO), 'source': 'https://github.com/Trentonom0r3/Ezsynth', 'commit': subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], text=True).strip(), 'license': 'AGPL-3.0', 'dll_sha256': actual, 'published_hash_match': True, 'python': sys.executable, 'python_version': sys.version, 'sd_environment_modified': False, 'full_ezsynth_sequence_test': 'NOT_RUN', 'raft_inference': 'NOT_RUN', 'art_quality': 'NOT_TESTED', 'backend_note': 'Pinned source _eb.py hardcodes AUTO; instance constant is mapped to CPU for this isolated smoke test. Vendor source unchanged.'}
log = ROOT / '日志/Ezsynth核心检查.json'
log.write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding='utf-8')
spec = importlib.util.spec_from_file_location('ezsynth_core_smoke', REPO / 'ezsynth/utils/_eb.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
runner = module.EbsynthRunner()
runner.EBSYNTH_BACKEND_AUTO = runner.EBSYNTH_BACKEND_CPU
print(json.dumps({'status': 'DLL_HASH_VERIFIED', 'backend': 'CPU', 'resolution': [128, 128]}, ensure_ascii=False), flush=True)
start = time.perf_counter()
try:
    runner.initialize_libebsynth()
    y, x = np.mgrid[:128, :128]
    guide = np.stack([x * 2, y * 2, (x + y) % 256], axis=-1).astype(np.uint8)
    style = np.stack([(x // 16 % 2) * 170 + 40, (y // 16 % 2) * 140 + 60, (x + y) % 220 + 20], axis=-1).astype(np.uint8)
    out, err = runner.run(style, [(guide, guide, 1.0)], patch_size=5, num_pyramid_levels=3, num_search_vote_iters=2, num_patch_match_iters=2)
    assert out.shape == style.shape and np.isfinite(err).all() and out.std() > 5
    mae = float(np.abs(out.astype(np.float32) - style.astype(np.float32)).mean())
    assert mae < 60, mae
    Image.fromarray(out).save(ROOT / '日志/Ezsynth_CPU核心_诊断图.png')
    status.update({'core_smoke': 'PASS', 'backend': 'CPU', 'resolution': [128,128], 'identity_guide_mae': mae, 'elapsed_seconds': round(time.perf_counter() - start, 3), 'interpretation': 'DLL loads and returns a valid image for synthetic identical guides only. No motion, face, lip or temporal quality claim.'})
except Exception as exc:
    status.update({'core_smoke': 'FAILED', 'error': str(exc), 'elapsed_seconds': round(time.perf_counter() - start, 3)})
    log.write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding='utf-8')
    raise
log.write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(status, ensure_ascii=False), flush=True)
