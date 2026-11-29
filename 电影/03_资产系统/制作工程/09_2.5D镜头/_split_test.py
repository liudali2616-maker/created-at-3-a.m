import sys, time, torch
sys.path.insert(0, r'E:\AI_Train\CosyVoice')
sys.path.insert(0, r'E:\AI_Train\CosyVoice\third_party\Matcha-TTS')
from cosyvoice.cli.cosyvoice import AutoModel

m = AutoModel(model_dir=r'E:\AI_Train\CosyVoice\pretrained_models\Fun-CosyVoice3-0.5B')
print('loaded', flush=True)

cases = [
    ('凌晨一点零八分，我的银行卡里，只剩两百八十七块三毛。', '用疲惫、压抑的语气低声说话，像深夜独自在心里念。'),
    ('昨天，我还是个夜班外卖员。今天，三年的路熟，换来一句系统判定违规。', '用疲惫、自嘲的语气说话，语速偏慢。'),
]
out = r'G:\创作\凌晨三点\电影\03_资产系统\制作工程\09_2.5D镜头\EP01\tts_cosy'
import os
os.makedirs(out, exist_ok=True)
for i, (text, instr) in enumerate(cases):
    t0 = time.time()
    chunks = []
    for s in ['凌晨一点零八分，', '我的银行卡里，', '只剩两百八十七块三毛。']:
        for res in m.inference_instruct2(s, instr + '<|endofprompt|>',
                                         r'E:\AI_Train\CosyVoice\asset\zero_shot_prompt.wav',
                                         stream=False, speed=1.1):
            chunks.append(res['tts_speech'].cpu())
    gap = torch.zeros(1, int(m.sample_rate * 0.18))
    merged = torch.cat(chunks[::2] + [gap] + chunks[1::2] if False else chunks, dim=1)
    import torchaudio
    p = os.path.join(out, '_test_split.wav')
    torchaudio.save(p, merged, m.sample_rate)
    dur = merged.shape[1] / m.sample_rate
    print('CASE%d dur %.2fs took %.0fs chars %d -> %.2f 字/秒' % (i, dur, time.time() - t0, len(text), len(text) / dur), flush=True)
