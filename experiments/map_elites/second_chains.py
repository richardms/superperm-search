"""Run the closed-chain audit on a numbered slice. Inputs in second_seeds.txt."""
import subprocess,sys,os,json,hashlib,importlib.util
from pathlib import Path

def probe(first,size,depth,cap):
    paths=Path("second_seeds.txt" if depth else "derived.txt").read_text().splitlines()[first:first+size]
    assert len(paths)==size
    exe="./second_chains.exe" if os.name=="nt" else "./second_chains"
    data=''.join(f'{z} {depth} {cap}\n' for z in paths)
    ans=subprocess.check_output([exe],input=data,text=True,timeout=180)
    lines=ans.splitlines()
    assert len(lines)==size
    for line in lines:
        if line.startswith("W "):
            spec=importlib.util.spec_from_file_location("verify_letters",Path("second_check.py"))
            mod=importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            mod.verify(line.split()[-1],5904)
    return dict(first=first,size=size,rows=depth,cap=cap,lines=lines,sha256=hashlib.sha256(ans.encode()).hexdigest())


def save(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj))
    os.replace(tmp, path)


def main():
    first, size, depth, cap = map(int, sys.argv[1:5])
    assert first >= 0 and size > 0 and depth >= 0 and cap > 0
    exe = Path("second_chains.exe" if os.name == "nt" else "second_chains")
    inputs = Path("second_seeds.txt" if depth else "derived.txt")
    key = hashlib.sha256(exe.read_bytes() + inputs.read_bytes()).hexdigest()
    cache = Path("fixed_replay") / key
    cache.mkdir(parents=True, exist_ok=True)
    lines = []
    for start in range(first, first + size, 10):
        request = os.getenv("PCSHARE_REQUEST")
        if Path("PAUSE").is_file() or (request and Path(request).is_file()):
            print("Incomplete, resume with the same command.", len(lines), "of", size, "checked.")
            return
        count = min(10, first + size - start)
        path = cache / f"{start}-{count}-{depth}-{cap}.json"
        part = json.loads(path.read_bytes()) if path.exists() else probe(start, count, depth, cap)
        assert [part[k] for k in ("first", "size", "rows", "cap")] == [start, count, depth, cap]
        batch = part["lines"]
        assert len(batch) == count
        assert hashlib.sha256(("\n".join(batch) + "\n").encode()).hexdigest() == part["sha256"]
        if any(row.startswith("W ") for row in batch):
            save(Path("record.json"), part)
            raise RuntimeError("Check witness in record.json")
        if any(row.split()[1] != "0" or row.split()[6] != "0" for row in batch):
            save(Path("unresolved.json"), part)
            raise RuntimeError("Incomplete chain enumeration in unresolved.json")
        if not path.exists():
            save(path, part)
        lines.extend(batch)
    assert len(lines) == size
    digest = hashlib.sha256(("\n".join(lines) + "\n").encode()).hexdigest()
    result = dict(first=first, size=size, rows=depth, cap=cap, lines=lines, sha256=digest)
    if len(sys.argv) > 5:
        target = Path(sys.argv[5])
        if target.exists():
            assert json.loads(target.read_bytes()) == result
        else:
            save(target, result)
    print("Verified", size, digest)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
