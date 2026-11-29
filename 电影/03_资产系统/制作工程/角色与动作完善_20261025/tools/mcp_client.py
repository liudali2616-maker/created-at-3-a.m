"""Invoke the real upstream STDIO MCP server; record every tool call locally."""
import argparse
import asyncio
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tool", default="get_scene_info")
    ap.add_argument("--code-file", type=Path)
    ap.add_argument("--args", default="{}")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--entrypoint", type=Path, help="Optional installed STDIO launcher")
    args = ap.parse_args()
    env = dict(os.environ, DISABLE_TELEMETRY="true", PYTHONUTF8="1",
               BLENDER_HOST="127.0.0.1", BLENDER_PORT="19876")
    params = StdioServerParameters(
        command=sys.executable, args=[str(args.entrypoint)] if args.entrypoint else ["-c", "from blender_mcp.server import main; main()"], env=env,
    )
    call_args = json.loads(args.args)
    if args.code_file:
        code = args.code_file.read_text(encoding="utf-8-sig")
        call_args["code"] = code
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            initialization = await session.initialize()
            if args.list:
                result = (await session.list_tools()).model_dump(mode="json")
            else:
                result = (await session.call_tool(args.tool, call_args)).model_dump(mode="json")
    record = {
        "time": datetime.now(timezone.utc).isoformat(),
        "transport": "MCP STDIO -> upstream MCP server -> loopback Blender bridge",
        "server": initialization.serverInfo.model_dump(mode="json"),
        "tool": "list_tools" if args.list else args.tool,
        "code_file": str(args.code_file) if args.code_file else None,
        "code_sha256": hashlib.sha256(call_args.get("code", "").encode()).hexdigest(),
        "result": result,
    }
    with (ROOT / "checks" / "mcp_calls.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    if args.out:
        args.out.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"tool": record["tool"], "saved": str(args.out),
                      "isError": result.get("isError", False)} if args.quiet else result,
                     ensure_ascii=False))
    if result.get("isError") or any(
        c.get("type") == "text" and c.get("text", "").startswith("Error")
        for c in result.get("content", [])
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
