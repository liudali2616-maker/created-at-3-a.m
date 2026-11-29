"""Download the official portable Blender with resumable byte ranges, then verify it."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import zipfile

VERSION = "4.5.14"
SIZE = 398661046
CHUNK = 4 * 1024 * 1024
ROOT = Path(r"E:\AI_Train\Blender")
DOWNLOADS = ROOT / "downloads"
PARTS = DOWNLOADS / "parts-4.5.14"
NAME = f"blender-{VERSION}-windows-x64.zip"
URL = f"https://download.blender.org/release/Blender4.5/{NAME}"
ARCHIVE = DOWNLOADS / NAME
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def status(state, detail, **extra):
    value = {"state": state, "detail": detail, "version": VERSION,
             "archive": str(ARCHIVE), "updated_at": datetime.now(timezone.utc).isoformat(), **extra}
    temporary = ROOT / "setup-status.tmp.json"
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(ROOT / "setup-status.json")
    print(f"{state}: {detail}", flush=True)


def fetch(index):
    start = index * CHUNK
    end = min(SIZE, start + CHUNK) - 1
    expected_size = end - start + 1
    destination = PARTS / f"{index:04d}.part"
    if destination.exists() and destination.stat().st_size == expected_size:
        return destination, expected_size
    result = subprocess.run([
        "curl.exe", "--fail", "--location", "--silent", "--show-error",
        "--retry", "3", "--retry-delay", "2", "--connect-timeout", "12",
        "--max-time", "150", "--speed-time", "35", "--speed-limit", "2048",
        "--range", f"{start}-{end}", "--output", str(destination),
        "--write-out", "%{http_code}", URL,
    ], capture_output=True, text=True, creationflags=NO_WINDOW)
    if result.returncode or result.stdout.strip() != "206":
        raise RuntimeError(f"Part {index} failed: HTTP {result.stdout.strip()}; {result.stderr[-400:]}")
    if destination.stat().st_size != expected_size:
        raise RuntimeError(f"Part {index}: incorrect response size")
    return destination, expected_size


def main():
    PARTS.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(ROOT).free < 3 * 1024**3:
        raise RuntimeError("At least 3 GiB free space is required")
    manifest = DOWNLOADS / f"blender-{VERSION}.sha256"
    if not manifest.exists():
        subprocess.run(["curl.exe", "--fail", "--location", "--silent", "--show-error",
                        "--connect-timeout", "12", "--max-time", "60", "--output", str(manifest),
                        f"https://download.blender.org/release/Blender4.5/blender-{VERSION}.sha256"],
                       check=True, creationflags=NO_WINDOW)
    expected_hash = next(line.split()[0].lower() for line in manifest.read_text().splitlines()
                         if line.split()[-1] == NAME)
    count = (SIZE + CHUNK - 1) // CHUNK
    status("downloading", "Resumable official byte-range download", downloaded_bytes=0,
           total_bytes=SIZE, parts_done=0, parts_total=count)
    completed = {}
    downloaded = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(fetch, index) for index in range(count)]
        for future in as_completed(futures):
            path, length = future.result()
            completed[int(path.stem)] = path
            downloaded += length
            status("downloading", f"{len(completed)}/{count} parts complete",
                   downloaded_bytes=downloaded, total_bytes=SIZE,
                   parts_done=len(completed), parts_total=count)
    status("verifying", "Assembling and checking official SHA256")
    assembly = DOWNLOADS / f"{NAME}.assembling"
    digest = hashlib.sha256()
    with assembly.open("wb") as output:
        for index in range(count):
            with completed[index].open("rb") as source:
                while block := source.read(1024 * 1024):
                    output.write(block)
                    digest.update(block)
    if digest.hexdigest() != expected_hash:
        raise RuntimeError("Official SHA256 mismatch; archive will not be extracted")
    assembly.replace(ARCHIVE)
    status("extracting", "Verified archive; extracting portable application")
    root_resolved = ROOT.resolve()
    with zipfile.ZipFile(ARCHIVE) as archive:
        for item in archive.infolist():
            if not (ROOT / item.filename).resolve().is_relative_to(root_resolved):
                raise RuntimeError("Archive member escapes installation directory")
        archive.extractall(ROOT)
    installed = ROOT / f"blender-{VERSION}-windows-x64"
    executable = installed / "blender.exe"
    (installed / "portable").mkdir(exist_ok=True)
    status("testing", "Checking executable and background command line")
    result = subprocess.run([str(executable), "--background", "--factory-startup", "--version"],
                            capture_output=True, text=True, timeout=60, creationflags=NO_WINDOW)
    if result.returncode or "Blender 4.5.14" not in result.stdout:
        raise RuntimeError(f"Blender version check failed: {result.stderr[-500:]}")
    (ROOT / "version.txt").write_text(result.stdout, encoding="utf-8")
    (ROOT / "runtime.json").write_text(json.dumps({
        "version": VERSION, "executable": str(executable), "archive": str(ARCHIVE),
        "sha256": expected_hash, "source": URL, "verified": True,
    }, indent=2), encoding="utf-8")
    # Remove only the exact byte-range files produced by this download.
    for path in completed.values():
        if path.resolve().is_relative_to(PARTS.resolve()):
            path.unlink()
    status("ready", str(executable), sha256=expected_hash)
    print(result.stdout.splitlines()[0], flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        status("failed", str(error))
        raise
