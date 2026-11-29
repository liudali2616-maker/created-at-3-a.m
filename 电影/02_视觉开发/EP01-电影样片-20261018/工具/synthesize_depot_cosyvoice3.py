"""Local, CPU-only, male-voice acting trial. Source novel is never modified."""
import gc
import json
import os
import random
import sys
import time
from pathlib import Path

for name, value in {"CUDA_VISIBLE_DEVICES": "-1", "OMP_NUM_THREADS": "2",
                    "MKL_NUM_THREADS": "2", "HF_HUB_OFFLINE": "1",
                    "TRANSFORMERS_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1"}.items():
    os.environ[name] = value
DLL = r"E:\AI_Train\sd-webui-aki-v4\py310\Library\bin"
os.environ["PATH"] = DLL + os.pathsep + os.environ["PATH"]
DLL_HANDLE = os.add_dll_directory(DLL)
sys.path.insert(0, r"E:\AI_Train\CosyVoice")
sys.path.insert(0, r"E:\AI_Train\CosyVoice\third_party\Matcha-TTS")

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig")) if len(sys.argv) > 1 else {}
OUT = ROOT / "配音" / CONFIG.get("out_name", "CosyVoice3-配送站-v1")
OUT.mkdir(parents=True, exist_ok=True)
STATE = OUT / "生成进度.json"


def status(stage, **details):
    data = {"stage": stage, "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"), **details}
    STATE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(data, ensure_ascii=True), flush=True)


def main():
    status("importing", device="CPU", threads=2)
    import numpy as np
    import soundfile as sf
    import torch
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    torch.manual_seed(3101801)
    random.seed(3101801)
    np.random.seed(3101801)
    from cosyvoice.cli.model import CosyVoiceModel

    def cpu_load(self, llm_model, flow_model, hift_model):
        for name, module, path in [("llm", self.llm, llm_model),
                                    ("flow", self.flow, flow_model), ("hift", self.hift, hift_model)]:
            status("loading_" + name)
            try:
                weights = torch.load(path, map_location="cpu", weights_only=True, mmap=True)
            except RuntimeError:
                weights = torch.load(path, map_location="cpu", weights_only=True)
            if name == "hift":
                weights = {key.replace("generator.", ""): value for key, value in weights.items()}
            module.load_state_dict(weights, strict=True)
            module.to("cpu").eval()
            del weights
            gc.collect()

    CosyVoiceModel.load = cpu_load
    # All three texts are already normalized Chinese; avoid optional network TN resources.
    import wetext
    class OfflineNormalizer:
        def __init__(self, *args, **kwargs):
            pass
        def normalize(self, text):
            return text
    wetext.Normalizer = OfflineNormalizer
    from cosyvoice.cli.cosyvoice import AutoModel
    status("loading_model", cuda_visible=torch.cuda.is_available())
    started = time.time()
    model = AutoModel(model_dir=r"E:\AI_Train\CosyVoice\pretrained_models\Fun-CosyVoice3-0.5B",
                      fp16=False, load_trt=False, load_vllm=False)
    ref = Path(CONFIG["reference"]) if "reference" in CONFIG else OUT / "男声音色参考-合成素材.wav"
    assert ref.exists(), ref
    rows = [
        ("01-六次电话", "我打了六次电话。", "用自然的成年男性声音说话，语速正常，克制地解释，略带不满，重读六次，不要拖长每个字。"),
        ("02-退件证据", "退件也交回去了。", "用自然的成年男性声音说话，语速正常，陈述自己已经做完的事情，保持克制，语气坚定。"),
        ("03-要求解释", "到底哪一步违规？", "用自然的成年男性声音说话，语速正常，压着不满认真追问，重读哪一步，疑问句尾收住，不要喊叫。"),
    ]
    rows = CONFIG.get("lines", rows)
    manifest = {"engine": "Fun-CosyVoice3-0.5B", "device": "CPU", "threads": 2,
                "voice_reference": str(ref), "voice_reference_origin": "Existing project synthetic Kokoro zm_010 male voice, not a real-person recording",
                "speed": CONFIG.get("speed", 1.0), "sample_rate": model.sample_rate, "load_seconds": time.time() - started,
                "quality_approved": False, "lines": []}
    for name, text, direction in rows:
        status("synthesizing", line=name, completed=len(manifest["lines"]), total=len(rows))
        start = time.time()
        chunks = []
        instruct = "You are a helpful assistant. " + direction + "<|endofprompt|>"
        with torch.inference_mode():
            for part in model.inference_instruct2(text, instruct, str(ref), stream=False,
                                                  speed=CONFIG.get("speed", 1.0), text_frontend=False):
                chunks.append(part["tts_speech"].detach().cpu())
        assert chunks, name
        pcm = torch.cat(chunks, dim=1).squeeze().numpy()
        path = OUT / (name + ".wav")
        sf.write(str(path), pcm, model.sample_rate, subtype="PCM_16")
        row = {"name": name, "text": text, "instruction": instruct, "file": str(path),
               "duration_seconds": len(pcm) / model.sample_rate,
               "render_seconds": time.time() - start, "peak": float(np.max(np.abs(pcm)))}
        manifest["lines"].append(row)
        (OUT / "声音生成记录.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        status("line_complete", **row, completed=len(manifest["lines"]), total=len(rows))
    status("complete", lines=len(manifest["lines"]), manifest=str(OUT / "声音生成记录.json"))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        status("failed", error=repr(exc))
        raise
