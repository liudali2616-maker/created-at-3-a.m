from pathlib import Path
import numpy as np
import soundfile as sf
import torch
from kokoro import KModel, KPipeline

ROOT = Path(__file__).resolve().parent
MODEL_DIR = ROOT / 'models'
OUT = ROOT / '对白'
OUT.mkdir(exist_ok=True)
REPO = 'hexgrad/Kokoro-82M-v1.1-zh'
torch.set_num_threads(4)
model = KModel(repo_id=REPO, config=str(MODEL_DIR / 'config.json'), model=str(MODEL_DIR / 'kokoro-v1_1-zh.pth')).to('cpu').eval()
pipeline = KPipeline(lang_code='z', repo_id=REPO, model=model, device='cpu')
lines = [
    ('对白-主管.wav', '系统判定的。', 'zm_020', 0.98),
    ('对白-周砚.wav', '我打了六次电话。退件也交回去了。到底哪一步违规？', 'zm_010', 0.94),
]
for filename, text, voice, speed in lines:
    voice_path = str(MODEL_DIR / 'voices' / f'{voice}.pt')
    chunks = [np.asarray(audio, dtype=np.float32) for _, _, audio in pipeline(text, voice=voice_path, speed=speed)]
    if not chunks:
        raise RuntimeError(f'No audio generated for {filename}')
    waveform = np.concatenate(chunks)
    path = OUT / filename
    sf.write(path, waveform, 24000, subtype='PCM_16')
    print(f'{filename}: voice={voice} duration={len(waveform)/24000:.3f}s bytes={path.stat().st_size}')
