"""Read-only speed / VRAM watchdog for a running LFM generation (SETUP-0077, measure C3).

It never touches the generator: it only reads <run-dir>/results.jsonl and status.json and samples nvidia-smi.
Every --interval seconds it appends one JSON line to --log; lines with "warn" list the problems found:
  - slow_rows:    mean tokens_per_second of the last --window completed rows below --min-tps
  - vram_high:    GPU memory used above --max-vram-mib
  - gpu_idle:     GPU utilisation below --min-util for --idle-samples consecutive samples
  - stalled:      no new completed row for --stall-minutes
Exits when status.json says completed/failed (after one final line), or when --until-file exists.

usage: watchdog.py --run-dir DIR [DIR2 ...] --log FILE.jsonl [--interval 60] [--window 3] [--min-tps 30]
"""
import argparse
import datetime as dt
import json
import subprocess
import time
from pathlib import Path


def rows(d):
    p = Path(d, "results.jsonl")
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass  # partially written last line
    return out


def status(d):
    try:
        return json.loads(Path(d, "status.json").read_text(encoding="utf-8")).get("status")
    except (OSError, json.JSONDecodeError):
        return None


def gpu():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,clocks.sm,power.draw",
                              "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=20).stdout
        u, m, c, p = [x.strip() for x in out.strip().split(",")]
        return {"util": float(u), "mem_mib": float(m), "sm_mhz": float(c), "watts": float(p)}
    except Exception as exc:  # noqa: BLE001 - monitoring must not crash
        return {"error": repr(exc)}


ap = argparse.ArgumentParser()
ap.add_argument("--run-dir", nargs="+", required=True)
ap.add_argument("--log", required=True)
ap.add_argument("--interval", type=int, default=60)
ap.add_argument("--window", type=int, default=3)
ap.add_argument("--min-tps", type=float, default=30.0)
ap.add_argument("--max-vram-mib", type=float, default=7600.0)
ap.add_argument("--min-util", type=float, default=50.0)
ap.add_argument("--idle-samples", type=int, default=5)
ap.add_argument("--stall-minutes", type=float, default=120.0)
ap.add_argument("--until-file")
a = ap.parse_args()

idle, last_n, last_change = 0, None, time.time()
while True:
    dirs = [d for d in a.run_dir if Path(d).exists()]
    active = next((d for d in dirs if status(d) == "running"), dirs[-1] if dirs else None)
    r = rows(active) if active else []
    if last_n != (active, len(r)):
        last_n, last_change = (active, len(r)), time.time()
    g = gpu()
    warn = []
    recent = [x["tokens_per_second"] for x in r[-a.window:]]
    if len(recent) == a.window and sum(recent) / len(recent) < a.min_tps:
        warn.append("slow_rows")
    if g.get("mem_mib", 0) > a.max_vram_mib:
        warn.append("vram_high")
    idle = idle + 1 if g.get("util", 100) < a.min_util else 0
    if idle >= a.idle_samples:
        warn.append("gpu_idle")
    if (time.time() - last_change) / 60 > a.stall_minutes:
        warn.append("stalled")
    st = status(active) if active else None
    line = {"at": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "run": active and Path(active).name,
            "status": st, "rows": len(r), "recent_tps": [round(x, 1) for x in recent],
            "last_peak_reserved_gib": round(r[-1]["peak_cuda_reserved_bytes"] / 2**30, 2) if r else None,
            "gpu": g, "warn": warn}
    with open(a.log, "a", encoding="utf-8") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")
    done_all = dirs and len(dirs) == len(a.run_dir) and all(status(d) in ("completed", "failed") for d in dirs)
    if done_all or (a.until_file and Path(a.until_file).exists()):
        break
    time.sleep(a.interval)
