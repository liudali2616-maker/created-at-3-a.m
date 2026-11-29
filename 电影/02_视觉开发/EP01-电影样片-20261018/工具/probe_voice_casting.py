import asyncio
import inspect
import json
from pathlib import Path

import edge_tts

OUT = Path(__file__).resolve().parents[1] / "配音" / "周砚-声线选角-v4"


async def main():
    print("list_voices", inspect.signature(edge_tts.list_voices), flush=True)
    print("Communicate", inspect.signature(edge_tts.Communicate), flush=True)
    for proxy in (None, "http://127.0.0.1:10808"):
        try:
            voices = await asyncio.wait_for(edge_tts.list_voices(proxy=proxy), timeout=18)
            selected = [v for v in voices if v.get("Locale", "").startswith("zh-CN") and v.get("Gender") == "Male"]
            (OUT / "当前可用男声.json").write_text(json.dumps({"proxy": proxy, "voices": selected}, ensure_ascii=False, indent=2), encoding="utf-8")
            print(json.dumps({"proxy": proxy, "voices": selected}, ensure_ascii=True), flush=True)
            return
        except Exception as exc:
            print(json.dumps({"proxy": proxy, "error": str(exc)}, ensure_ascii=True), flush=True)
    raise RuntimeError("No reachable voice-list endpoint")


if __name__ == "__main__":
    asyncio.run(main())
