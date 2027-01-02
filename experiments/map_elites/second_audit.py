"""Verify the 3,283-path panel from second_evidence.py all. Local CPU only."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path

spec = importlib.util.spec_from_file_location("second_chains", Path("second_chains.py"))
chains = importlib.util.module_from_spec(spec)
spec.loader.exec_module(chains)


def main():
    data = json.loads(Path("second_derived.json").read_bytes())
    paths = Path("derived.txt").read_bytes()
    assert hashlib.sha256(paths).hexdigest() == data["derived_sha256"]
    assert len(paths.splitlines()) == data["paths"] == 3283
    cache = Path("chain_replay")
    cache.mkdir(exist_ok=True)
    lines = []
    for first, size, digest in data["blocks"]:
        request = os.getenv("PCSHARE_REQUEST")
        if Path("PAUSE").is_file() or (request and Path(request).is_file()):
            print("Incomplete audit. Resume with the same command to verify the full digest.")
            return
        assert first == len(lines)
        p = cache / f"{first}.json"
        if not p.exists():
            result = chains.probe(first, size, 0, 4000000)
            if any(row.startswith("W ") for row in result["lines"]):
                Path("record.json").write_text(json.dumps(result))
                raise RuntimeError("Check witness in record.json")
            tmp = p.with_suffix(".tmp")
            tmp.write_text(json.dumps(result))
            os.replace(tmp, p)
        result = json.loads(p.read_bytes())
        part = result["lines"]
        assert len(part) == size
        assert hashlib.sha256(("\n".join(part) + "\n").encode()).hexdigest() == digest
        for row in part:
            visits, cap, whole, extra, nodes, peak, longer, *hist = row.split()
            assert cap == extra == longer == "0"
            assert 0 < int(visits) <= 4000000 and int(nodes) > 0
            if len(lines) < 312:
                assert whole == "0" and hist == []
            else:
                assert whole == "14" and hist == ["5,30,14"]
            lines.append(row)
        print("Checked", len(lines), flush=True)
    assert len(lines) == data["paths"]
    assert hashlib.sha256(("\n".join(lines) + "\n").encode()).hexdigest() == data["lines_sha256"]


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
