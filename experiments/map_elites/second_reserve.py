"""Reserve a compatible set of one or three 3-cycles. One input covers a paired block."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys


def run(first, count, draws=30000):
    plans = [(i, t, g, draws, 171000 + 10*i + t)
             for i in range(first, first + count) for t in (1, 3) for g in (0, 1)]
    data = "".join(" ".join(map(str, p)) + "\n" for p in plans)
    exe = "./second_reserve" + (".exe" if os.name == "nt" else "")
    out = subprocess.check_output([exe], input=data, text=True, timeout=190)
    lines = out.splitlines()
    if not any(x.startswith(("W ", "U ")) for x in lines):
        assert len(lines) == len(plans)
        for j, (line, (i, t, g, n, seed)) in enumerate(zip(lines, plans)):
            r = line.split()
            assert r[0] == "R" and list(map(int, r[1:6])) == [i, t, g, seed, n]
            assert len(r) == 16+t
            # Distinct visits include rejected children in both arms.
            assert int(r[7]) >= int(r[8]) >= int(r[10]) >= int(r[11])
            assert int(r[9]) >= int(r[10])
            if g:
                assert r[15:-1] == lines[j-1].split()[15:-1]
    return dict(first=first, size=count, draws=draws, lines=lines,
                sha256=hashlib.sha256(out.encode()).hexdigest())


def digest(lines):
    return hashlib.sha256(("\n".join(lines) + "\n").encode()).hexdigest()


def paused():
    return any(Path(os.getenv(key, "PAUSE")).exists()
               for key in ("PCSHARE_REQUEST", "FOLD_PAUSE", "AUTO_PAUSE")) or Path("PAUSE").exists()


def checked(data, first, count, sha):
    cache = Path("reserve_replay")
    cache.mkdir(exist_ok=True)
    path = cache / f"{first}.json"
    result = json.loads(path.read_bytes()) if path.exists() else run(first, count)
    lines = result["lines"]
    if any(line.startswith(("W ", "U ")) for line in lines):
        name = "record" if any(line.startswith("W ") for line in lines) else "unresolved"
        Path(name + ".json").write_text(json.dumps(result))
        raise RuntimeError("Check " + name + ".json")
    assert len(lines) == count * 4 and digest(lines) == result["sha256"] == sha
    rows = [list(map(int, line.split()[1:-1])) for line in lines]
    assert rows == data["rows"][4*first:4*(first+count)]
    if not path.exists():
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(result))
        os.replace(tmp, path)
    print("verified", first, count, sha, flush=True)
    return lines


def audit(data, inventory=False):
    # Recreate the selected panel from the complete output of each paired block.
    spec = importlib.util.spec_from_file_location("evidence", Path("second_evidence.py"))
    ev = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ev)
    earlier = Path("derived.txt").read_bytes()
    assert hashlib.sha256(earlier).hexdigest() == json.loads(
        Path("second_derived.json").read_bytes())["derived_sha256"]
    skip = set(earlier.decode().splitlines())
    skip.update(map(ev.canonical, Path("second_seeds.txt").read_text().splitlines()))
    best = {}
    for block in data["blocks"]:
        if paused():
            return
        for line in checked(data, *block):
            r = line.split()
            if r[-1] == "-":
                continue
            z = ev.canonical(r[-1])
            if z in skip:
                continue
            key = (int(r[2]), z)
            best[key] = min(int(r[12]), best.get(key, 721))
    panel = sorted((t, h, z) for (t, z), h in best.items())
    extra = data["extra"]
    assert digest([z for t, h, z in panel]) == extra["paths_sha256"]
    assert [[t, h] for t, h, z in panel] == [row[:2] for row in extra["checks"]]
    exe = "./second_chains" + (".exe" if os.name == "nt" else "")
    if inventory:
        compare_placements(exe, panel, extra)
        return
    lines = []
    for i in range(0, len(panel), 20):
        if paused():
            return
        part = panel[i:i+20]
        text = "".join(f"{z} 0 30000000\n" for t, h, z in part)
        out = subprocess.check_output([exe], input=text, text=True, timeout=180)
        result = out.splitlines()
        if any(row.startswith("W ") for row in result):
            Path("record.json").write_text(json.dumps(result))
            raise RuntimeError("Check witness in record.json")
        assert result == [r[2] for r in extra["checks"][i:i+20]]
        lines.extend(result)
    assert digest(lines) == extra["lines_sha256"]
    print("verified", len(panel), "additional paths")


def compare_placements(exe, panel, extra):
    # Compare labelled ring sets, ignoring the possible choices of exit maps.
    seeds = Path("second_seeds.txt").read_text().splitlines()
    seed_rows = json.loads(Path("second_chains43.json").read_bytes())["lines"]
    work = [(z, 43, line) for z, line in zip(seeds, seed_rows)]
    work.extend((z, 0, check[2]) for (t, h, z), check in zip(panel, extra["checks"]) if t == 3)
    assert len(work) == 503
    sets = []
    for i in range(0, len(work), 20):
        if paused():
            return
        part = work[i:i+20]
        inputs = "".join(f"{z} {n} 30000000\n" for z, n, _ in part)
        out = subprocess.check_output([exe, "--placements"], input=inputs, text=True, timeout=180)
        stream = iter(out.splitlines())
        for z, n, expected in part:
            rows = [next(stream) for _ in range(156)]
            assert all(row.startswith("P ") for row in rows) and next(stream) == expected
            assert len(set(rows)) == 156
            sets.append(frozenset(rows))
        assert next(stream, None) is None
    for label, sample in (("seeds", sets[:250]), ("children", sets[250:]), ("all", sets)):
        print(label, "paths", len(sample), "distinct inventories", len(set(sample)),
              "common placements", len(frozenset.intersection(*sample)),
              "union", len(frozenset.union(*sample)))


def main():
    if sys.argv[1:2] in (["--verify"], ["--audit"], ["--inventory"]):
        data = json.loads(Path("second_reserved.json").read_bytes())
        if sys.argv[1] != "--verify":
            audit(data, sys.argv[1] == "--inventory")
        else:
            first, count = map(int, sys.argv[2:4])
            block = next(b for b in data["blocks"] if b[:2] == [first, count])
            checked(data, *block)
        return
    r = run(*map(int, sys.argv[1:4]))
    for line in r["lines"]:
        if line.startswith("W "):
            Path("record.json").write_text(json.dumps(r))
        if line.startswith("U "):
            Path("unresolved.json").write_text(json.dumps(r))
    if len(sys.argv) > 4:
        p = Path(sys.argv[4])
        if p.exists():
            assert json.loads(p.read_bytes()) == r
        else:
            p.write_text(json.dumps(r))
    print(r["sha256"], len(r["lines"]), [x[:105] for x in r["lines"][:4]])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
