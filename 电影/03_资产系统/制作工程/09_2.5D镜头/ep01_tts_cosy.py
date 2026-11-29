"""用 CosyVoice3 做零样本人声克隆，为 EP01 配周砚的声音。

Fun-CosyVoice3-0.5B 不带内置音色，用官方 asset/zero_shot_prompt.wav 这段真人录音
做参考，克隆出同音色的男声，再配合 instruct 模式用自然语言指令控制情绪。

用法：
    E:\\AI_Train\\CosyVoice\\.venv\\Scripts\\python.exe ep01_tts_cosy.py --preview
    E:\\AI_Train\\CosyVoice\\.venv\\Scripts\\python.exe ep01_tts_cosy.py --all
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

COSY_HOME = Path(r"E:\AI_Train\CosyVoice")
sys.path.insert(0, str(COSY_HOME))
sys.path.insert(0, str(COSY_HOME / "third_party" / "Matcha-TTS"))

import torch  # noqa: E402
import torchaudio  # noqa: E402

from cosyvoice.cli.cosyvoice import AutoModel  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PROJ = ROOT / "电影" / "06_生成与后期" / "EP01-全片重制"
OUT_DIR = HERE / "EP01" / "tts_cosy"
MODEL_DIR = COSY_HOME / "pretrained_models" / "Fun-CosyVoice3-0.5B"
PROMPT_WAV = COSY_HOME / "asset" / "zero_shot_prompt.wav"
PROMPT_TEXT = "希望你以后能够做的比我还好呦。"

# 三段对白原文不在时码表里，从分镜与配音稿补回
DIALOGUE_TEXT = {
    "对白-主管.wav": "系统判定的。",
    "对白-周砚.wav": "我打了六次电话。退件也交回去了。到底哪一步违规？",
    "对白-司机.wav": "前面到了。兄弟，那片巷子早没人住了。",
}

# 数字与符号改写成中文读法，避免没有文本前端时读法出错
NUMBER_FIXES = {
    "287.30": "两百八十七块三毛",
    "3800": "三千八百",
    "01:08": "一点零八分",
    "01:12": "一点十二分",
    "03:00": "三点",
    "04:00": "四点",
    "404": "四零四",
    "17": "十七",
    "NY-2026-0001": "N Y 二零二六零零零一",
    "3.0": "三",
    "01": "零一",
    "15": "十五",
    "30": "三十",
    "1": "一",
    "2": "二",
    "3": "三",
    "4": "四",
    "5": "五",
    "6": "六",
    "7": "七",
}


def fix_numbers(text):
    import re
    out = text
    for k, v in NUMBER_FIXES.items():
        if k in out:
            out = out.replace(k, v)
    # 剩下的孤立数字逐个转汉字
    def repl(m):
        d = m.group(0)
        return NUMBER_FIXES.get(d, d)
    out = re.sub(r"\d+", lambda m: NUMBER_FIXES.get(m.group(0), m.group(0)), out)
    return out


def load_model():
    t0 = time.time()
    m = AutoModel(model_dir=str(MODEL_DIR))
    print(f"[cosy] 模型加载 {time.time() - t0:.1f}s", flush=True)
    return m


def save_chunk(out_path, chunks):
    merged = torch.cat(chunks, dim=1)
    torchaudio.save(str(out_path), merged, cosy.sample_rate)
    return merged.shape[1] / cosy.sample_rate


def split_sentences(text, max_len=22):
    """按标点切成短句，逐句生成再拼接。

    整句一次性交给模型时，节奏很容易跑偏（有的句子被拖成两倍长），
    切短之后每句独立生成，时长可控，语气也更稳。
    """
    import re
    parts = re.findall(r"[^，,。！？；;、\n]+[，,。！？；;、]?", text)
    out = []
    buf = ""
    for p in parts:
        if not p:
            continue
        if len(buf) + len(p) <= max_len:
            buf += p
        else:
            if buf:
                out.append(buf)
            buf = p
    if buf:
        out.append(buf)
    return out or [text]


def gen_zero_shot(model, text, out_path, prompt_text=PROMPT_TEXT, prompt_wav=PROMPT_WAV, speed=1.0):
    """CosyVoice3 的零样本克隆：prompt_text 末尾必须带 <|endofprompt|>。"""
    chunks = []
    for res in model.inference_zero_shot(text, prompt_text + "<|endofprompt|>", str(prompt_wav), stream=False, speed=speed):
        chunks.append(res["tts_speech"])
    if not chunks:
        return 0.0
    merged = torch.cat(chunks, dim=1)
    torchaudio.save(str(out_path), merged, model.sample_rate)
    return merged.shape[1] / model.sample_rate


def gen_instruct(model, text, instruction, out_path, prompt_wav=PROMPT_WAV, speed=1.3):
    """CosyVoice3 的指令模式：克隆音色 + 用自然语言指定情绪。

    按标点切句后逐句生成，句间插入 180 毫秒停顿，合成一段完整语音。
    """
    sentences = split_sentences(text)
    chunks = []
    gap = torch.zeros(1, int(model.sample_rate * 0.18), dtype=torch.float32, device="cpu")
    for i, s in enumerate(sentences):
        for res in model.inference_instruct2(s, instruction + "<|endofprompt|>", str(prompt_wav), stream=False, speed=speed):
            chunks.append(res["tts_speech"].cpu())
        if i != len(sentences) - 1:
            chunks.append(gap.clone())
    if not chunks:
        return 0.0
    merged = torch.cat(chunks, dim=1)
    torchaudio.save(str(out_path), merged, model.sample_rate)
    return merged.shape[1] / model.sample_rate


def preview(model):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    line = "凌晨一点零八分，我的银行卡里，只剩两百八十七块三毛。"
    variants = [
        ("A_克隆_默认", None),
        ("B_克隆_疲惫压抑", "用疲惫、压抑、克制的语气低声说话，像深夜独自对着手机说话。"),
        ("C_克隆_警觉", "用警觉、紧绷的语气说话，语速稍快。"),
        ("D_克隆_恐惧", "用恐惧、强忍情绪的语气说话，气息不稳。"),
    ]
    for name, instr in variants:
        out = OUT_DIR / f"试听_{name}.wav"
        t0 = time.time()
        if instr:
            dur = gen_instruct(model, line, instr, out)
        else:
            dur = gen_zero_shot(model, line, out)
        print(f"  {name}: {dur:.2f}s  ({time.time() - t0:.1f}s)", flush=True)


def build_all(model):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cues = json.loads((PROJ / "动画工程" / "配音与时码.json").read_text(encoding="utf-8"))
    # 情绪分组：按段落内容给不同的表演指令
    instruct_map = {
        "01": ("用疲惫、压抑、低沉的语气低声说话，像深夜独自在心里念。", "旁白"),
        "02": ("用疲惫、自嘲的语气说话，语速偏慢。", "旁白"),
        "03": ("用困惑、失落的语气说话。", "旁白"),
        "04": ("用急躁、无奈的语气说话。", "旁白"),
        "05": ("用平静但压抑的语气说话，带一点疲惫。", "旁白"),
        "06": ("用回忆、缓慢的语气说话。", "旁白"),
        "07": ("用低沉、缓慢的语气念出，像在读刻着的字。", "旁白"),
        "08": ("用强忍情绪、略微发紧的语气说话。", "旁白"),
        "09": ("用警觉、困惑的语气说话，尾音上扬。", "旁白"),
        "10": ("用克制、逐条确认的语气说话。", "旁白"),
        "11": ("用沉重、不祥的语气说话。", "旁白"),
        "12": ("用压抑、警觉的语气说话。", "旁白"),
        "13": ("用困惑转为震惊的语气说话，尾音发颤。", "旁白"),
        "14": ("用克制、果断的语气说话。", "旁白"),
        "15": ("用冷静、逐条念出的语气说话。", "旁白"),
        "16": ("用冷静、逐条念出的语气说话。", "旁白"),
        "17": ("用不安、警觉的语气说话。", "旁白"),
        "18": ("用平静、低沉的语气说话。", "旁白"),
        "19": ("用观察、谨慎的语气说话。", "旁白"),
        "20": ("用犹豫、谨慎的语气说话。", "旁白"),
        "21": ("用紧张、强忍恐惧的语气说话，最后一句放轻。", "旁白"),
    }
    dialogue_instruct = {
        "对白-主管.wav": ("用公事公办、冷淡的语气说，像在敷衍一句提问。", "对白"),
        "对白-周砚.wav": ("用压着火气、克制但强硬的语气说话，像在据理力争。", "对白"),
        "对白-司机.wav": ("用随意、带点提醒意味的语气说话，像在跟人闲聊。", "对白"),
    }

    manifest = []
    for c in cues["cues"]:
        name = c["file"]
        key = name.replace(".wav", "")
        if name in dialogue_instruct:
            instr, kind = dialogue_instruct[name]
            text = DIALOGUE_TEXT.get(name, "")
        else:
            instr, kind = instruct_map.get(key, ("用自然、克制的语气低声说话。", "旁白"))
            text = c.get("text") or ""
        if not text:
            continue
        spoken = fix_numbers(text)
        out = OUT_DIR / name
        t0 = time.time()
        dur = gen_instruct(model, spoken, instr, out)
        manifest.append({
            "file": name, "kind": kind, "instruction": instr, "text": text, "spoken": spoken,
            "old_start": c["start"], "old_end": c["end"], "new_duration": round(dur, 3),
            "gen_seconds": round(time.time() - t0, 1),
        })
        print(f"  {name:<14} {dur:6.2f}s (原 {c['end'] - c['start']:5.2f}s)  {time.time() - t0:.0f}s", flush=True)
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("TTS_COSY_DONE", OUT_DIR)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    model = load_model()
    if args.preview:
        preview(model)
    elif args.all:
        build_all(model)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
