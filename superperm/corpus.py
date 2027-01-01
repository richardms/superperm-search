"""Build a varied collection of valid n = 7 strings just above the record.

Length is fixed by the kernel's score: length = 5908 - score/5 for n = 7, so scores 15, 10, 5, 0,
-5, -10 give 5905 ... 5910. What was tried (6 Dec 2026):

- Random kernels with a wanted score: 350 tried, none completable (large ones are refuted at once,
  small ones time out). Kernels cut out of the record kernel: none completable either.
- Many different trees for one kernel that is known to be completable: works. The solver is asked
  again and again for a tree that differs from all earlier ones. The record kernel has exactly 4
  trees (up to depth 40); the kernels "5" (5908) and 66666-66666-66666-66666 (5907) have very many.

So the builder takes a list of kernels, tries each once, and keeps asking the ones that work for
more trees. Every string is checked by the evaluator before it is kept, and strings that are the
same up to renaming the symbols or reading backwards are kept once. Each record can be rebuilt
from (kernel, two_cycles) with `rebuild`; `decode` reads both back off a string.
"""
from __future__ import annotations

import itertools
import json
import random
import time
from pathlib import Path

from .complete_tree import complete_tree
from .evaluator import evaluate
from .kernel import build_route, make_kernel, tables
from .route import route_to_string

WANTED_7 = {15: 5905, 10: 5906, 5: 5907, 0: 5908, -5: 5909, -10: 5910}


def canonical(s: str) -> str:
    """The smaller of the string and its reverse, each renamed so symbols appear in order 1, 2, 3 ..."""
    best = None
    for t in (s, s[::-1]):
        names: dict[str, str] = {}
        c = "".join(names.setdefault(ch, str(len(names) + 1)) for ch in t)
        best = c if best is None or c < best else best
    return best


def rebuild(digits: str, two_cycles, n: int = 7) -> str | None:
    kernel = make_kernel(digits, n=n)
    route = None if kernel is None else build_route(kernel, two_cycles)
    return None if route is None else route_to_string(route, n)


def relabel_from_start(s: str) -> str:
    """Rename symbols so the string starts 1234567..."""
    names: dict[str, str] = {}
    return "".join(names.setdefault(ch, str(len(names) + 1)) for ch in s)


def decode(s: str, n: int = 7):
    """Read the kernel text and the tree 2-cycles off a kernel-and-tree string.

    Returns (kernel text, sorted 2-cycle numbers), or None if the string is not of that form
    (checked by rebuilding it). The string is first renamed to start 12...n.
    """
    from .route import hamiltonian_route

    s = relabel_from_start(s)
    t = tables(n)
    try:
        route = hamiltonian_route(s, n).tolist()
    except Exception:
        return None
    if route[0] != 0:
        return None
    nxt = {a: b for a, b in zip(route, route[1:])}
    w1, w2, w3, w4, w1_inv, tc = (x.tolist() for x in (t.w1, t.w2, t.w3, t.w4, t.w1_inv, t.tc))
    used: dict[int, int] = {}
    for a, b in nxt.items():
        if b == w2[a] and b != w1[a]:
            used[tc[a]] = used.get(tc[a], 0) + 1
    full = sorted(i for i, k in used.items() if k == n - 1)
    is_full = set(full)
    text, entry, d = "", 0, 1
    for _ in range(t.n_cycles + 1):
        x = w1_inv[entry]
        b = nxt.get(x)
        if b is None:
            text += str(d)
            break
        if b == w2[x] and tc[x] not in is_full:
            d, entry = d + 1, b
        elif b == w3[x]:
            text, d, entry = text + str(d), 1, b
        elif b == w4[x]:
            text, d, entry = text + str(d) + "-", 1, b
        else:
            return None
    else:
        return None
    return (text, full) if rebuild(text, full, n) == s else None


def small_kernels(n: int = 7, max_digits: int = 3, wanted=None) -> list[str]:
    """Every kernel of up to max_digits digits (joined by weight-3 or weight-4 edges) with a wanted score."""
    wanted = WANTED_7 if wanted is None else wanted
    out = []
    for k in range(1, max_digits + 1):
        for digits in itertools.product(range(1, n), repeat=k):
            for joins in itertools.product(("", "-"), repeat=k - 1):
                text = "".join(str(d) + j for d, j in zip(digits, joins + ("",)))
                kernel = make_kernel(text, n=n)
                if kernel is not None and kernel.score in wanted:
                    out.append(text)
    return out


def variants(text: str, n: int = 7, wanted=None) -> list[str]:
    """Kernels one small change away from a good one, with a wanted score: one join switched between
    weight 3 and weight 4, one digit changed, or the first or last digit dropped."""
    wanted = WANTED_7 if wanted is None else wanted
    parts: list[list[str]] = []
    for ch in text:
        if ch == "-":
            parts[-1][1] = "-"
        else:
            parts.append([ch, ""])
    cands = set()
    for i in range(len(parts)):
        if i < len(parts) - 1:
            q = [list(x) for x in parts]
            q[i][1] = "" if q[i][1] else "-"
            cands.add("".join(a + b for a, b in q))
        for d in range(1, n):
            q = [list(x) for x in parts]
            q[i][0] = str(d)
            cands.add("".join(a + b for a, b in q))
    cands.add("".join(a + b for a, b in parts[1:]))
    cands.add("".join(a + b for a, b in parts[:-1]).rstrip("-"))
    out = []
    for c in sorted(cands - {text, ""}):
        kernel = make_kernel(c, n=n)
        if kernel is not None and kernel.score in wanted:
            out.append(c)
    return out


def more_trees(text: str, found, n: int = 7, count: int = 20, seconds: float = 30.0, workers: int = 1,
               seed: int = 0, max_depth: int = 40, hint=None):
    """Up to `count` further verified strings from one kernel, each from a tree different from all in `found`.

    Returns (records, status of the last solve, seconds of the first solve, exhausted). exhausted is
    True when the solver proved there is no further tree at all.
    """
    kernel = make_kernel(text, n=n)
    if kernel is None:
        return [], "bad-kernel", 0.0, True
    rng = random.Random(seed)
    found = [list(x) for x in found]
    m = (tables(n).n_cycles - len(kernel.cycles)) // (n - 2)
    records, first, status, misses = [], None, "none", 0
    for k in range(2 * count):
        if len(records) >= count:
            break
        # mostly ask for a tree far from the earlier ones; fall back to "any other tree"
        # ask for a tree a little way from every earlier one, starting the solver from the latest;
        # this walks steadily away from the first tree. Fall back to "any other tree" after a miss.
        diff = 1 if misses or not found else min(m, rng.choice((1, 4, 8, 12)))
        status, route, chosen, used = complete_tree(kernel, seconds=seconds, max_depth=max_depth, workers=workers,
                                                    seed=seed + k, exclude=found, min_diff=diff,
                                                    hint=found[-1] if found else hint)
        if first is None:
            first = used
        if status != "solved":
            if diff == 1:
                return records, status, first, status == "infeasible"
            misses += 1
            continue
        s = route_to_string(route, n)
        ev = evaluate(s, n)
        if not ev.valid:
            raise AssertionError(f"solver returned an invalid string for kernel {text}")
        found.append(chosen)
        records.append({"n": n, "length": ev.length, "score": kernel.score, "kernel": text,
                        "two_cycles": chosen, "seconds": used, "string": s})
    return records, status, first, False


def _job(args):
    text = args[0]
    try:
        return text, more_trees(*args)
    except Exception as exc:  # keep the pool alive; the failure is logged
        return text, ([], f"error: {exc}", 0.0, True)


def build(out: str | Path, kernels, hours: float, processes: int = 4, workers: int = 1, n: int = 7,
          seconds: float = 30.0, seed: int = 0, per_job: int = 20, max_per_kernel: int = 1500,
          max_per_length: int = 5000, max_depth: int = 40, known=()):
    """Run for a fixed time over a list of kernel texts. Writes in `out`:

    known: strings already known. Those of kernel-and-tree form are put in the corpus first, their
    kernels are added to the list, and their trees start the solver off (needed for small kernels,
    which the solver cannot complete from nothing in reasonable time).

    strings_<length>.txt   one verified string per line
    corpus.jsonl           one line per string: length, score, kernel, two_cycles (no string)
    kernels.jsonl          one line per job: kernel, status, seconds, strings kept
    Safe to stop and start again: earlier results are read back first.
    """
    from multiprocessing import Pool

    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    seen, counts, trees, dead = set(), {}, {}, set()
    for f in out.glob("strings_*.txt"):
        for line in f.read_text().split():
            seen.add(canonical(line))
            counts[len(line)] = counts.get(len(line), 0) + 1
    for f in (out.parent / "gathered").glob("strings_*.txt"):    # strings of other experiments: known, not counted
        seen.update(canonical(line) for line in f.read_text().split())
    if (out / "corpus.jsonl").exists():
        for x in (out / "corpus.jsonl").read_text().splitlines():
            r = json.loads(x)
            trees.setdefault(r["kernel"], []).append(r["two_cycles"])
    if (out / "kernels.jsonl").exists():
        for x in (out / "kernels.jsonl").read_text().splitlines():
            r = json.loads(x)
            if r.get("finished"):
                dead.add(r["kernel"])
    kernels = list(kernels)
    first_known = []
    with open(out / "corpus.jsonl", "a") as corpus:
        for s in known:
            d = decode(s, n)
            if d is None or canonical(s) in seen or not evaluate(s, n).valid:
                continue
            seen.add(canonical(s))
            text, tree = d
            s = relabel_from_start(s)
            with open(out / f"strings_{len(s)}.txt", "a") as f:
                f.write(s + "\n")
            corpus.write(json.dumps({"n": n, "length": len(s), "score": make_kernel(text, n=n).score, "kernel": text,
                                     "two_cycles": tree, "seconds": 0, "source": "known"}) + "\n")
            counts[len(s)] = counts.get(len(s), 0) + 1
            trees.setdefault(text, []).append(tree)
            first_known.append(text)
    kernels = list(dict.fromkeys(first_known)) + kernels
    todo = [k for k in dict.fromkeys(kernels) if k not in dead and make_kernel(k, n=n) is not None]

    def nearest_tree(k):
        """A tree of the known kernel sharing the longest beginning with k, as a first guess."""
        best, best_len = None, -1
        for other, ts in trees.items():
            common = next((i for i, (a, b) in enumerate(zip(other, k)) if a != b), min(len(other), len(k)))
            if ts and common > best_len:
                best, best_len = ts[0], common
        return best
    t = tables(n)
    standard = t.n_perms + (n - 1) + t.n_cycles - 1 + t.n_cycles // (n - 2) - 1     # 5908 for n = 7
    length_of = {k: standard - make_kernel(k, n=n).score // (n - 2) for k in todo}
    deadline = time.time() + hours * 3600
    busy: dict[str, object] = {}
    jobs = 0
    with Pool(processes) as pool, open(out / "corpus.jsonl", "a") as corpus, open(out / "kernels.jsonl", "a") as log:
        while True:
            if time.time() < deadline:
                for k in list(todo):
                    if len(busy) >= processes:
                        break
                    if k in busy:
                        continue
                    if len(trees.get(k, ())) >= max_per_kernel or counts.get(length_of[k], 0) >= max_per_length:
                        todo.remove(k)
                        continue
                    jobs += 1
                    busy[k] = pool.apply_async(_job, ((k, trees.get(k, []), n, per_job, seconds, workers,
                                                       seed + 1000 * jobs, max_depth,
                                                       None if trees.get(k) else nearest_tree(k)),))
                    todo.remove(k)
                    todo.append(k)             # go round the kernels in turn
            if not busy:
                break
            ready = [k for k, p in busy.items() if p.ready()]
            if not ready:
                time.sleep(0.2)
                continue
            for k in ready:
                text, (records, status, used, exhausted) = busy.pop(k).get()
                kept = 0
                for r in records:
                    trees.setdefault(text, []).append(r["two_cycles"])
                    s = r.pop("string")
                    c = canonical(s)
                    if c in seen:
                        continue
                    seen.add(c)
                    if len(s) != r["length"] or not all(p in s for p in ("1234567", "7654321", "2143657")):
                        raise AssertionError("string check failed")
                    with open(out / f"strings_{r['length']}.txt", "a") as f:
                        f.write(s + "\n")
                    corpus.write(json.dumps(r) + "\n")
                    corpus.flush()
                    counts[r["length"]] = counts.get(r["length"], 0) + 1
                    kept += 1
                finished = exhausted or (not records and not trees.get(text))
                if finished and text in todo:
                    todo.remove(text)
                kernel = make_kernel(text, n=n)
                log.write(json.dumps({"kernel": text, "score": kernel.score, "cycles": len(kernel.cycles),
                                      "status": status, "seconds": used, "kept": kept,
                                      "total": len(trees.get(text, ())), "finished": finished}) + "\n")
                log.flush()
    return counts


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default="data/corpus/first_corpus")
    ap.add_argument("--kernels", help="file of kernel texts, one per line, tried in order")
    ap.add_argument("--known", nargs="*", default=[], help="files or folders of known strings to start from")
    ap.add_argument("--variants", action="store_true", help="also try kernels one change away from the known ones")
    ap.add_argument("--small", type=int, default=0, help="also try every kernel of up to this many digits")
    ap.add_argument("--hours", type=float, default=1.0)
    ap.add_argument("--processes", type=int, default=4)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--seconds", type=float, default=30.0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--per-job", type=int, default=20)
    ap.add_argument("--max-per-kernel", type=int, default=1500)
    ap.add_argument("--max-per-length", type=int, default=5000)
    a = ap.parse_args()
    kernels = [x.strip() for x in open(a.kernels).read().split() if x.strip()] if a.kernels else []
    known = []
    for path in a.known:
        files = sorted(Path(path).rglob("*.txt")) if Path(path).is_dir() else [Path(path)]
        for f in files:
            known += [x for x in f.read_text().split() if len(x) > 5000 and set(x) <= set("1234567")]
    extra = []
    if a.variants:
        for s in known:
            d = decode(s)
            if d is not None and d[0] not in kernels:
                kernels.append(d[0])
        for k in list(kernels):
            extra += variants(k)
    if a.small:
        extra += small_kernels(7, a.small)
    random.Random(a.seed).shuffle(extra)
    print(build(a.out, kernels + extra, a.hours, a.processes, a.workers, 7, a.seconds, a.seed, a.per_job,
                a.max_per_kernel, a.max_per_length, known=known))
