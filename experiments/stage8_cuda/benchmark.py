"""Windows PC Share entry point. Never writes to the CPU reference directory."""
import json
import os
from pathlib import Path
import runpy
import sys
import time

HERE = Path(__file__).resolve().parent
RUNS = HERE.parent
STATE = RUNS.parent / ".pcshare" / "state.json"
CASE = "local-v1"
BLOCKS = (153, 17, 416, 280)
check = runpy.run_path(str(HERE / "compare.py"))

def held():
    paths = [Path(os.environ[k]) for k in ("PCSHARE_REQUEST","STAGE8_HOLD","STAGE8_MODAL_HOLD")]
    if any(p.exists() for p in paths + [HERE / "PAUSE"]):
        return True
    state = json.loads(STATE.read_bytes().decode("utf-8-sig"))
    names = {"stage8-cuda","stage8-benchmark","mixed-eight","stage8-modal"}
    if state.get("restart") or any(h["owner"]=="codex" and h["name"] in names
                                  for h in state.get("holds",[])):
        return True
    jobs = state["jobs"]
    if any(j["owner"]=="codex" and j["name"] in names and
           any(j.get(k) for k in ("pause","paused","drain","stop")) for j in jobs):
        return True
    gpu = [j for j in jobs if j["gpu"] and j["running"]]
    if not (len(gpu)==1 and gpu[0]["name"]=="stage8-cuda" and gpu[0]["owner"]=="codex"
            and gpu[0].get("checkpoint") and gpu[0]["threads"]==1):
        raise RuntimeError("No exclusive PC Share allocation for stage8-cuda")
    return False

def run():
    if os.name!="nt" or not os.environ.get("PCSHARE_REQUEST") or len(sys.argv)!=2:
        raise RuntimeError("Use Start-CudaBenchmark.ps1 in the D drive staging directory")
    before = time.monotonic()
    end = before + 3120
    os.chdir(HERE)
    saved = Path(sys.argv[1]).resolve(strict=True)
    os.environ["STAGE8_HOLD"] = str(RUNS / "2026-12-22-takeover" / "PAUSE-AUTO-RESUME")
    os.environ["STAGE8_MODAL_HOLD"] = str(RUNS / "stage8-benchmark" / "stage8-dec28" / "PAUSE")
    if held():
        print("HELD before launch",flush=True)
        return
    sources = json.loads((HERE/"build-lock.json").read_bytes())
    for name, sha in sources.items():
        check["require"](check["sha"]((HERE / name).read_bytes())==sha, f"changed build input {name}")
    for key in check["MANIFEST"]:
        check["original"](key, (saved / (key + ".bin")).read_bytes())
    rows = []
    for b in BLOCKS:
        if held() or time.monotonic() + 5 >= end:
            break
        row = check["trial"](HERE/"Stage8Cuda.exe", CASE, b, end, saved, checkpoint_test=b==153)
        if row is None:
            if time.monotonic()+6 < end and not held():
                raise RuntimeError("unexpected incomplete run")
            break
        rows.append(row)
    summary = check["summary"](rows)
    summary["this_turn_seconds"] = time.monotonic()-before
    summary["complete"] = len(rows)==len(BLOCKS)
    print("SUITE",json.dumps(summary),flush=True)
    if rows:
        check["publish"](HERE/"runs"/CASE/"suite.json", summary)

if __name__=="__main__":
    run()
