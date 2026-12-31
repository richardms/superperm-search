"""Read-only CPU reference check. No search code consumes a reference record."""
import hashlib
import json
import os
import time
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MANIFEST = json.loads((ROOT / "cpu-manifest.json").read_bytes())
WIDTH, CAPACITY, ROUNDS, EARLY = 65536, 6000000, 64, 1

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def sha(body):
    return hashlib.sha256(body).hexdigest()

def original(key, body):
    item = MANIFEST[key]
    require(len(body) == item["size"] and sha(body) == item["sha256"],
            f"reference SHA-256 or size mismatch on {key}")
    require(body.split(b"\n", 2)[1].decode("ascii") == item["header"],
            f"reference header mismatch on {key}")

def compare(folder, block, saved=None):
    key = f"b{block}"
    for item in ("initial", key):
        name = item + ".bin"
        output = (folder / name).read_bytes()
        if saved is not None:
            reference = (saved / name).read_bytes()
            original(item, reference)
            if output != reference:
                pos = next((k for k,(a,b) in enumerate(zip(output, reference))
                            if a != b), min(len(output), len(reference)))
                raise RuntimeError(f"first difference in {name} at byte {pos}")
        original(item, output)
    metrics = json.loads((folder / f"{key}.json").read_bytes())
    fields = ("block", "roots", "nodes", "hits", "passes", "peak")
    numbers = [int(x) for x in MANIFEST[key]["header"].split()[1:]]
    require([metrics[x] for x in fields] == numbers, f"GPU counters differ on {key}")
    require(metrics["bytes"] == len(output) and metrics["gpu_search_seconds"] > 0
            and metrics["steps"] > 0 and metrics["cpu_replay_nodes"] > 0,
            f"invalid timings or size on {key}")
    metrics.update(sha256=sha(output), initial_sha256=MANIFEST["initial"]["sha256"],
                   byte_compared=saved is not None,
                   gpu_Mps=metrics["nodes"] / metrics["gpu_search_seconds"] / 1e6)
    return metrics

def publish(path, value):
    tmp = path.with_suffix(".partial")
    tmp.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    require(json.loads(tmp.read_bytes()) == value, f"failed write to {path}")
    tmp.replace(path)

def trial(program, case, block, deadline, saved=None, checkpoint_test=False):
    folder = ROOT / "runs" / case
    folder.mkdir(parents=True, exist_ok=True)
    record = folder / f"b{block}.verified.json"
    if record.exists():
        old = json.loads(record.read_bytes())
        metrics = compare(folder, block, saved)
        require(all(old[k] == v for k, v in metrics.items()), "verified receipt changed")
        print("ALREADY VERIFIED", block, flush=True)
        return old
    seconds = min(3210, int(deadline - time.monotonic()))
    if seconds < 5:
        return None
    work = folder / f"b{block}.work"
    prior = (folder / f"b{block}.json").exists()
    params = [str(program), "--case", case, "--width", str(WIDTH), "--cap", str(CAPACITY),
              "--rounds", str(ROUNDS), "--variant", str(EARLY), "--seconds", str(seconds)]
    if checkpoint_test:
        params.append("--roundtrip")
    params.append(str(block))
    start = time.monotonic()
    log = folder / f"b{block}.log"
    with log.open("a", encoding="utf-8") as f:
        with subprocess.Popen(params, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, errors="replace") as proc:
            for line in proc.stdout:
                print(line, end="", flush=True)
                f.write(line)
                f.flush()
        require(proc.returncode == 0, f"CUDA worker exit {proc.returncode} on block {block}")
    wall = time.monotonic() - start
    if not (folder / f"b{block}.json").exists():
        print("INCOMPLETE", block, "saved queue" if work.exists() else "before block", flush=True)
        return None
    metrics = compare(folder, block, saved)
    transcript = log.read_text(encoding="utf-8")
    if checkpoint_test:
        require(f"CHECKPOINT OK b{block}" in transcript and
                (f"RELOADED b{block}" in transcript or f"RESUME b{block}" in transcript),
                "failed checkpoint exercise")
    full = not metrics["resumed"] and not prior
    metrics.update(width=WIDTH, capacity=CAPACITY, burst=ROUNDS, early=EARLY,
                   process_seconds=wall if full else None,
                   process_Mps=metrics["nodes"] / wall / 1e6 if full else None,
                   checkpoint_test=checkpoint_test, binary_sha256=sha(program.read_bytes()))
    publish(record, metrics)
    print("BYTE MATCH" if saved else "HASH MATCH", block, metrics["sha256"],
          "GPU M/s", round(metrics["gpu_Mps"], 3), "process M/s",
          round(metrics["process_Mps"], 3) if full else "resumed or already complete", flush=True)
    return metrics

def summary(rows):
    nodes = sum(m["nodes"] for m in rows)
    gpu = sum(m["gpu_search_seconds"] for m in rows)
    wall = sum(m["process_seconds"] or 0 for m in rows)
    return dict(blocks=[m["block"] for m in rows], nodes=nodes, gpu_seconds=gpu,
                gpu_Mps=nodes / gpu / 1e6 if gpu else None,
                process_seconds=wall if all(m["process_seconds"] for m in rows) else None,
                process_Mps=nodes / wall / 1e6 if wall and all(m["process_seconds"] for m in rows) else None,
                total_replay_seconds=sum(m["cpu_replay_seconds"] for m in rows))
