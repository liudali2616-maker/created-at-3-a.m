from pathlib import Path
import json
import numpy as np
import soundfile as sf
import torch
from kokoro import KModel, KPipeline

HERE = Path(__file__).resolve().parent
MODEL_DIR = HERE.parent / 'models'
OUT = HERE / '对白'
PREVIEW = HERE / '试听'
OUT.mkdir(exist_ok=True)
PREVIEW.mkdir(exist_ok=True)
REPO = 'hexgrad/Kokoro-82M-v1.1-zh'
SR = 24000
torch.set_num_threads(4)
model = KModel(repo_id=REPO, config=str(MODEL_DIR / 'config.json'), model=str(MODEL_DIR / 'kokoro-v1_1-zh.pth')).to('cpu').eval()
pipeline = KPipeline(lang_code='z', repo_id=REPO, model=model, device='cpu')

def synthesize(text, voice, speed):
    chunks = [np.asarray(audio, dtype=np.float32) for _, _, audio in pipeline(text, voice=str(MODEL_DIR / 'voices' / f'{voice}.pt'), speed=speed)]
    if not chunks:
        raise RuntimeError(f'No audio generated for {text!r}')
    return np.concatenate(chunks)

def trim_and_pad(audio, head=0.025, tail=0.08):
    win = int(SR * 0.01)
    frame_rms = np.array([np.sqrt(np.mean(audio[i:i + win] ** 2)) for i in range(0, len(audio), win)])
    active = np.flatnonzero(frame_rms >= max(0.003, frame_rms.max() * 0.015))
    if not len(active):
        raise RuntimeError('Voice activity detector found no speech')
    first = max(0, int(active[0] * win - head * SR))
    last = min(len(audio), int((active[-1] + 1) * win + tail * SR))
    return np.concatenate((np.zeros(int(head * SR), dtype=np.float32), audio[first:last], np.zeros(int(tail * SR), dtype=np.float32)))

manager_speed = 1.15
manager = trim_and_pad(synthesize('系统判定的。', 'zm_020', manager_speed))
phrases = [
    ('我打了六次电话！', 'zm_010', 1.25),
    ('退件也交回去了。', 'zm_010', 1.25),
    ('到底哪一步违规？', 'zm_010', 1.25),
]
line_audio = []
timings = []
cursor = 0.0
pause = 0.18
for index, (text, voice, speed) in enumerate(phrases, 1):
    audio = trim_and_pad(synthesize(text, voice, speed))
    name = f'周砚-快节奏-第{index}句-{voice}.wav'
    sf.write(PREVIEW / name, audio, SR, subtype='PCM_16')
    line_audio.append((cursor, audio))
    timings.append({'text': text, 'voice': voice, 'speed': speed, 'relativeStartSeconds': round(cursor, 3), 'durationSeconds': len(audio) / SR, 'preview': name})
    cursor += len(audio) / SR + pause

zhou_duration = max(start + len(audio) / SR for start, audio in line_audio) + 0.06
zhou = np.zeros(round(zhou_duration * SR), dtype=np.float32)
for start, audio in line_audio:
    at = round(start * SR)
    zhou[at:at + len(audio)] += audio
sf.write(OUT / '对白-周砚.wav', zhou, SR, subtype='PCM_16')
sf.write(OUT / '对白-主管.wav', manager, SR, subtype='PCM_16')
preview_parts = []
for i, (_, audio) in enumerate(line_audio):
    if i:
        preview_parts.append(np.zeros(round(pause * SR), dtype=np.float32))
    preview_parts.append(audio)
sf.write(PREVIEW / '周砚-快节奏带情绪断句试听.wav', np.concatenate(preview_parts), SR, subtype='PCM_16')

dialogue_start = 2.62
subtitle_rows = [(.3, max(.45, .3 + len(manager) / SR - .08), '系统判定的。')]
for i, ((text, _, _), meta) in enumerate(zip(phrases, timings)):
    start = dialogue_start + meta['relativeStartSeconds'] + .025
    spoken_end = dialogue_start + meta['relativeStartSeconds'] + meta['durationSeconds'] - .07
    next_start = dialogue_start + timings[i + 1]['relativeStartSeconds'] + .025 if i + 1 < len(timings) else 8.25
    end = min(next_start - .03, spoken_end)
    subtitle_rows.append((start, max(start + .1, end), text))

metadata = {
    'engine': 'Kokoro-82M-v1.1-zh', 'license': 'Apache-2.0', 'device': 'CPU',
    'performanceNote': 'Faster conversational pacing (1.25x), shorter 0.18s inter-phrase pauses, punctuation-directed emphasis; local model has no explicit emotion control.',
    'dialogue': [
        {'text': '系统判定的。', 'voice': 'zm_020', 'speed': manager_speed, 'durationSeconds': len(manager) / SR, 'startSeconds': .3},
        *[dict(meta, startSeconds=dialogue_start + meta['relativeStartSeconds']) for meta in timings],
    ],
    'subtitles': [{'startSeconds': round(a, 3), 'endSeconds': round(b, 3), 'text': text} for a, b, text in subtitle_rows],
    'zhouTrackDurationSeconds': len(zhou) / SR,
}
(HERE / 'dialogue_timing.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')
for item in metadata['dialogue']:
    print(f"{item['text']} | {item['voice']} | speed={item['speed']} | {item['durationSeconds']:.2f}s")
print(f"Main line track: {len(zhou) / SR:.2f}s; pauses={pause:.2f}s")
