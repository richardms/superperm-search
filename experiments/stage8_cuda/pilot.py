"""Bounded validation on an already provisioned Linux GPU. No provider requests."""
import json
import os
from pathlib import Path
import runpy
import time

ROOT = Path(__file__).resolve().parent
CASE = "pilot-v1"

def run():
    if not os.sys.platform.startswith("linux"):
        raise RuntimeError("Linux only. On Richard's PC use Start-CudaBenchmark.ps1.")
    if os.environ.get("STAGE8_PILOT") != "validate":
        raise RuntimeError("Set STAGE8_PILOT=validate on an authorised test machine")
    control = runpy.run_path(str(ROOT / "compare.py"))
    folder = ROOT / "runs" / CASE
    # Reject reuse to keep the pilot timings independent of any cached output.
    folder.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    rows = []
    for b in (153, 17, 416):
        if (ROOT / "PAUSE").exists():
            break
        row = control["trial"](ROOT / "Stage8Cuda", CASE, b, start + 780,
                               checkpoint_test=(b == 153))
        if row is None:
            break
        rows.append(row)
    result = control["summary"](rows)
    result["elapsed_s"] = time.monotonic() - start
    result["complete"] = len(rows) == 3
    control["publish"](folder / "pilot.json", result)
    print(json.dumps(result), flush=True)
    return 0 if result["complete"] else 2

if __name__ == "__main__":
    raise SystemExit(run())
