"""Get character timings for the selected synthetic voice, using the official ASR demo."""
import json
import os
from pathlib import Path

os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"
from gradio_client import Client, handle_file

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "配音" / "周砚-声线选角-v4"
source = OUT / "B-温和松弛-试听.wav"
client = Client("https://qwen-qwen3-asr.hf.space", token=None, verbose=False, max_workers=1,
                download_files=str(OUT / "对齐返回"), httpx_kwargs={"timeout": 40}, analytics_enabled=False)
try:
    print("ALIGNING_SELECTED_B", flush=True)
    job = client.submit(handle_file(str(source)), "Chinese", True, api_name="/transcribe")
    result = job.result(timeout=180)
    (OUT / "B-自动转写与逐字对齐.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=True), flush=True)
finally:
    client.close()
