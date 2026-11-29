from pathlib import Path
import numpy as np
import soundfile as sf
import torch
from kokoro import KModel, KPipeline

ROOT = Path(__file__).resolve().parent
MODEL_DIR = ROOT / 'models'
OUT = ROOT / '试听'
OUT.mkdir(exist_ok=True)
REPO = 'hexgrad/Kokoro-82M-v1.1-zh'
TEXT = '我打了六次电话。退件也交回去了。到底哪一步违规？'
torch.set_num_threads(4)
model = KModel(repo_id=REPO, config=str(MODEL_DIR / 'config.json'), model=str(MODEL_DIR / 'kokoro-v1_1-zh.pth')).to('cpu').eval()
pipeline = KPipeline(lang_code='z', repo_id=REPO, model=model, device='cpu')
for voice in ('zm_010', 'zm_020'):
    voice_path = str(MODEL_DIR / 'voices' / f'{voice}.pt')
    chunks = []
    for graphemes, phonemes, audio in pipeline(TEXT, voice=voice_path, speed=0.94):
        chunks.append(np.asarray(audio, dtype=np.float32))
    if not chunks:
        raise RuntimeError(f'No audio generated for {voice}')
    waveform = np.concatenate(chunks)
    path = OUT / f'周砚-{voice}-试听.wav'
    sf.write(path, waveform, 24000, subtype='PCM_16')
    print(f'{voice}: chunks={len(chunks)} duration={len(waveform)/24000:.3f}s bytes={path.stat().st_size}')
