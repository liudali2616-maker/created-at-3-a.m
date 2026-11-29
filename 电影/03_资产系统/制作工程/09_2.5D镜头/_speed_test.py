import sys, time, torch
sys.path.insert(0, r'E:\AI_Train\CosyVoice')
sys.path.insert(0, r'E:\AI_Train\CosyVoice\third_party\Matcha-TTS')
from cosyvoice.cli.cosyvoice import AutoModel

fp16 = len(sys.argv) > 1 and sys.argv[1] == 'fp16'
m = AutoModel(model_dir=r'E:\AI_Train\CosyVoice\pretrained_models\Fun-CosyVoice3-0.5B', fp16=fp16)
print('loaded fp16=%s' % fp16, flush=True)
t0 = time.time()
dur = 0.0
for res in m.inference_instruct2(
    '凌晨一点零八分，我的银行卡里，只剩两百八十七块三毛。',
    '用疲惫、压抑的语气低声说话。<|endofprompt|>',
    r'E:\AI_Train\CosyVoice\asset\zero_shot_prompt.wav',
    stream=False,
):
    dur = res['tts_speech'].shape[1] / m.sample_rate
dt = time.time() - t0
print('RESULT dur %.2fs  took %.1fs  rtf %.2f' % (dur, dt, dt / dur), flush=True)
