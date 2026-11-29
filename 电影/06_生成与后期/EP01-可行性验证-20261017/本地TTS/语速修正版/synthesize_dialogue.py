from pathlib import Path
import json
import numpy as np
import soundfile as sf
import torch
from kokoro import KModel, KPipeline

ROOT = Path(__file__).resolve().parent
MODEL_DIR = ROOT.parent / 'models'
OUT = ROOT / '对白'
PREVIEW = ROOT / '试听'
OUT.mkdir(exist_ok=True)
PREVIEW.mkdir(exist_ok=True)
REPO = 'hexgrad/Kokoro-82M-v1.1-zh'
SR = 24000
torch.set_num_threads(4)
model = KModel(repo_id=REPO, config=str(MODEL_DIR / 'config.json'), model=str(MODEL_DIR / 'kokoro-v1_1-zh.pth')).to('cpu').eval()
pipeline = KPipeline(lang_code='z', repo_id=REPO, model=model, device='cpu')


def synthesize(text, voice, speed):
    chunks = [np.asarray(audio, dtype=np.float32) for _, _, audio in pipeline(
        text, voice=str(MODEL_DIR / 'voices' / f'{voice}.pt'), speed=speed
    )]
    if not chunks:
        raise RuntimeError(f'No audio generated for {text!r}')
    return np.concatenate(chunks)


def trim_and_pad(audio, head=0.035, tail=0.16):
    win = int(SR * 0.01)
    frame_rms = np.array([
        np.sqrt(np.mean(audio[i:i + win] ** 2))
        for i in range(0, len(audio), win)
    ])
    active = np.flatnonzero(frame_rms >= max(0.003, frame_rms.max() * 0.015))
    if not len(active):
        raise RuntimeError('Voice activity detector found no speech')
    first = max(0, int(active[0] * win - head * SR))
    last = min(len(audio), int((active[-1] + 1) * win + tail * SR))
    return np.concatenate((np.zeros(int(head * SR), dtype=np.float32), audio[first:last],
                           np.zeros(int(tail * SR), dtype=np.float32)))


manager = trim_and_pad(synthesize('系统判定的。', 'zm_020', 1.0))
phrases = [
    ('我打了六次电话。', 'zm_010', 1.0, 0.0),
    ('退件也交回去了。', 'zm_010', 1.0, 2.684),
    ('到底哪一步违规？', 'zm_010', 1.0, 5.527),
]
line_audio = []
timings = []
for index, (text, voice, speed, start) in enumerate(phrases, 1):
    audio = trim_and_pad(synthesize(text, voice, speed))
    path = PREVIEW / f'周砚-第{index}句-{voice}.wav'
    sf.write(path, audio, SR, subtype='PCM_16')
    line_audio.append((start, audio))
    timings.append({
        'text': text, 'voice': voice, 'speed': speed, 'relativeStartSeconds': start,
        'durationSeconds': len(audio) / SR, 'preview': path.name,
    })

zhou_duration = max(start + len(audio) / SR for start, audio in line_audio) + 0.12
zhou = np.zeros(round(zhou_duration * SR), dtype=np.float32)
for start, audio in line_audio:
    at = round(start * SR)
    if at + len(audio) > len(zhou):
        zhou = np.pad(zhou, (0, at + len(audio) - len(zhou)))
    zhou[at:at + len(audio)] += audio

sf.write(OUT / '对白-主管.wav', manager, SR, subtype='PCM_16')
sf.write(OUT / '对白-周砚.wav', zhou, SR, subtype='PCM_16')
preview = np.concatenate([audio if i == 0 else np.concatenate((np.zeros(int(0.55 * SR), dtype=np.float32), audio))
                          for i, (_, audio) in enumerate(line_audio)])
sf.write(PREVIEW / '周砚-三句停顿-正常语速试听.wav', preview, SR, subtype='PCM_16')

dialogue_start = 2.981
subtitle_rows = [(.3, 2.60, '系统判定的。')]
for i, ((text, _, _, relative_start), meta) in enumerate(zip(phrases, timings)):
    start = dialogue_start + relative_start
    actual_end = start + meta['durationSeconds'] - 0.16
    next_start = dialogue_start + phrases[i + 1][3] if i + 1 < len(phrases) else 10.9
    end = min(next_start - 0.12, actual_end + 0.32)
    if end <= start:
        raise RuntimeError(f'Subtitle timing collapsed for phrase {i + 1}')
    subtitle_rows.append((start, end, text))

metadata = {
    'engine': 'Kokoro-82M-v1.1-zh', 'license': 'Apache-2.0', 'device': 'CPU',
    'dialogue': [
    {'text': '系统判定的。', 'voice': 'zm_020', 'speed': 1.0,
         'durationSeconds': len(manager) / SR, 'startSeconds': 0.3},
        *[dict(meta, startSeconds=dialogue_start + meta['relativeStartSeconds']) for meta in timings],
    ],
    'subtitles': [{'startSeconds': round(a, 3), 'endSeconds': round(b, 3), 'text': text}
                  for a, b, text in subtitle_rows],
    'zhouTrackDurationSeconds': len(zhou) / SR,
}
(ROOT / 'dialogue_timing.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')
for item in metadata['dialogue']:
    print(f"{item['text']} | {item['voice']} | {item.get('durationSeconds', 0):.2f}s")
print(f"Main line track: {len(zhou) / SR:.2f}s")
