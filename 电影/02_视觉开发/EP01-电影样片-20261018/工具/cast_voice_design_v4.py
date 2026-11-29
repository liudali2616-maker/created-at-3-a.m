"""Audition two fictional male voices via Qwen's public VoiceDesign demo."""
import hashlib
import json
import os
import shutil
import time
import wave
from pathlib import Path

os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"
from gradio_client import Client

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "配音" / "周砚-声线选角-v4"
OUT.mkdir(parents=True, exist_ok=True)
TEXT = "我打了六次电话。退件也交回去了。到底哪一步违规？"
BEHAVIOR = "语速略快、利落，像日常对话。前两句讲清事实，最后一句带一点克制的不满，认真向对方追问，音量适中，句尾收住。"
TAKES = [
    ("A-清亮自然", "三十岁左右的成年男性，普通话。干净清亮的中等声区，有自然胸声支撑，咬字清晰利落，精神清醒。声音自然、真实，不是少年音，没有播音腔。" + BEHAVIOR),
    ("B-温和松弛", "三十岁左右的成年男性，普通话。中等声区，音色温润柔和，松弛亲近，有真实生活感，自然胸声带少许呼吸感。不压低嗓子，没有播音腔。" + BEHAVIOR),
]


def status(stage, **details):
    result = {"stage": stage, "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"), **details}
    (OUT / "声线设计进度.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=True), flush=True)


def main():
    manifest = {"engine": "Qwen3-TTS-12Hz-1.7B-VoiceDesign", "endpoint": "https://huggingface.co/spaces/Qwen/Qwen3-TTS",
                "voice_origin": "Fictional adult male voices designed from descriptions; no real-person reference uploaded.",
                "inference": "official public demo, anonymous", "local_gpu_used": False,
                "text": TEXT, "quality_approved": False, "takes": []}
    status("connecting")
    client = Client("https://qwen-qwen3-tts.hf.space", token=None, verbose=False, max_workers=1,
                    download_files=str(OUT / "原始返回"), httpx_kwargs={"timeout": 40}, analytics_enabled=False)
    try:
        for name, description in TAKES:
            started = time.time()
            status("generating", take=name, completed=len(manifest["takes"]))
            job = client.submit(TEXT, "Chinese", description, api_name="/generate_voice_design")
            output = job.result(timeout=200)
            if not output or not output[0]:
                raise RuntimeError(str(output))
            source = Path(output[0])
            assert source.is_file(), output
            path = OUT / (name + "-原始.wav")
            shutil.copy2(source, path)
            with wave.open(str(path), "rb") as wav:
                info = {"sample_rate": wav.getframerate(), "channels": wav.getnchannels(),
                        "duration_seconds": wav.getnframes() / wav.getframerate(), "sample_width": wav.getsampwidth()}
            manifest["takes"].append({"name": name, "description": description, "file": str(path),
                                      "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                                      "seconds_to_generate": time.time() - started, "service_status": output[1:], **info})
            (OUT / "声线设计记录.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            status("take_complete", take=name, completed=len(manifest["takes"]), **info)
    finally:
        client.close()
    status("complete", completed=len(manifest["takes"]))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        status("failed", error=repr(exc))
        raise
