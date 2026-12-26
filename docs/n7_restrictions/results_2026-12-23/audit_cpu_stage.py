"""Read-only integrity/totals audit of an immutable completed MixedEight stage.

Mirrors the saved-record checks in CpuEightBuild/MixedEight.cpp without taking
the active campaign's exclusive lock. This is a checkpoint audit, not a proof
of the search reductions or of compatibility of its partial leads.
"""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import hashlib
import json
import re


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_record(path):
    raw = path.read_bytes()
    first, body = raw.split(b"\n", 1)
    value = 14695981039346656037
    for byte in body:
        value = ((value ^ byte) * 1099511628211) & 0xffffffffffffffff
    require(first == str(value).encode(), f"Bad checksum: {path}")
    head = body.split(b"\n", 1)[0].split()
    offset = body.find(b"MASKS\n")
    require(offset >= 0, f"Missing masks: {path}")
    return raw, body, head, len(body) - offset - 6


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage_dir", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    directory = args.stage_dir.resolve()
    summary_path = directory / "summary.txt"
    summary_bytes = summary_path.read_bytes()
    summary = summary_bytes.decode()
    require(re.search(r"Complete\s+\|\s+Stage", summary), "Stage not complete")
    block_match = re.search(r"Stage blocks (\d+) / (\d+).*?roots in saved blocks (\d+) / (\d+)", summary)
    blocks, block_total, root_count, root_total = map(int, block_match.groups())
    require(blocks == block_total == 4096 and root_count == root_total, "Incomplete summary")
    target = tuple(map(int, re.search(r"Prefixes saved (\d+).*?exact endings (\d+).*?leads (\d+).*?largest union (\d+)", summary).groups()))
    present = {p.name for p in directory.glob("b*.bin")}
    require(present == {f"b{i}.bin" for i in range(blocks)}, "Missing or extra block files")
    raw, body, head, sample_bytes = read_record(directory / "initial.bin")
    nodes, hits, leads, peak = map(int, head)
    require(nodes >= hits >= leads >= 0 and 0 <= peak <= 720, "Invalid initial counters")
    require(sample_bytes == 93 * min(65536, leads), "Invalid initial sample length")
    initial = [nodes, hits, leads, peak]
    digest = hashlib.sha256(raw)
    total_bytes = len(raw)
    roots = 0
    tag = None
    for index in range(blocks):
        path = directory / f"b{index}.bin"
        raw, body, head, sample_bytes = read_record(path)
        require(len(head) == 7, f"Malformed header: {path}")
        label = head[0].decode()
        block, count, n, h, passed, best = map(int, head[1:])
        if tag is None:
            tag = label
            require(label.startswith(f"mixed8-v1-{directory.name.split('-', 1)[1]}-"), "Wrong stage tag")
            require(int(label.rsplit('-', 4)[2]) == root_total, "Wrong root count in tag")
            require(int(label.rsplit('-', 4)[3]) == blocks, "Wrong block count in tag")
        require(label == tag and block == index, f"Wrong identity: {path}")
        require(count == len(range(index, root_total, blocks)), f"Wrong root assignment: {path}")
        require(n >= h >= passed >= 0 and 0 <= best <= 720, f"Invalid counters: {path}")
        require(sample_bytes == 93 * min(1024, passed), f"Invalid sample length: {path}")
        nodes += n
        hits += h
        leads += passed
        peak = max(peak, best)
        roots += count
        digest.update(raw)
        total_bytes += len(raw)
        if (index + 1) % 512 == 0:
            print(f"Audited {index + 1}/{blocks} saved blocks", flush=True)
    require((nodes, hits, leads, peak) == target and roots == root_total, "Summary totals do not match saved records")
    require(summary_path.read_bytes() == summary_bytes, "Summary changed during audit")
    result = {
        "stage_dir": str(directory),
        "stage": int(directory.name.split('-', 1)[0]),
        "audited_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "search_complete": True,
        "integrity_audit_passed": True,
        "blocks": blocks,
        "roots": roots,
        "prefixes": nodes,
        "exact_endings": hits,
        "partial_leads": leads,
        "largest_union": peak,
        "initial_counters": initial,
        "tag": tag,
        "record_bytes": total_bytes,
        "concatenated_records_sha256": digest.hexdigest(),
        "summary_sha256": hashlib.sha256(summary_bytes).hexdigest(),
        "validation": "All saved FNV checksums, identities, deterministic block root counts, counter bounds, mask stream lengths, and aggregate summary totals matched.",
        "scope": "Integrity and totals audit of saved records; partial leads need compatibility checks and do not establish complete superpermutations or an exclusion."
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_suffix(".tmp")
    temporary.write_text(json.dumps(result, indent=2) + "\n")
    temporary.replace(args.output)
    print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    main()
