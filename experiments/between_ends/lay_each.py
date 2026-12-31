"""The ends of each main path laid anew, one start at a time, every laid main path decided (issue 289).

The same candidates as `extend.py` (issue 50): STRIP rows cut at one end (the right end, then the left through the
mirror image), every run of 1 to L rows whose value is that of the rows cut plus DELTA laid back with the joins
JOINS, each distinct extension once.  Each is decided by the exact loop solver (`settle`, CAP nodes) and, where that
stops at its cap, by the SAT finisher (`satfin.finish`, SECONDS).  `extend.py` gives every job of every start to one
pool at once, which ran out of memory on starts deep inside the gap in M; this takes one start at a time and can be
stopped and started again at a completed-start boundary: starts whose valid summary is in OUT are skipped.
If a write is interrupted or a summary disagrees with its rows, refuse to append and preserve OUT. Copy only a verified
complete prefix to a new output file, or rerun into a fresh file; do not count an incomplete start as decided.

    python experiments/between_ends/lay_each.py STARTS.jsonl FIRST LAST L DELTA STRIP JOINS CAP SECONDS OUT.jsonl

STARTS.jsonl: one main path a line ("route"); starts FIRST .. LAST-1 are laid.  OUT.jsonl gets a line for each laid
main path that works or stays open ("start", "route", "settle", "sat" and "sat_seconds" when the SAT finisher was
asked, "loops" of the finish found and, from the SAT finisher, "string", then "M" and "rows"), and one summary line
per start: "summary" (the verdicts: "works", "dead" from `settle`; "sat_works", "sat_dead", "sat_open"),
"extensions" (main paths laid) and "seconds".
"""
from __future__ import annotations

from collections import Counter
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "sym_chains"))
if str(ROOT / "experiments" / "sat_finish") not in sys.path:   # appended: its folder must not shadow others
    sys.path.append(str(ROOT / "experiments" / "sat_finish"))


def lay_start(route: str, L: int, delta: int, codes, strip: int, cap: int, seconds: float, i: int = 0):
    """-> (rows of the laid main paths that work or stay open, summary line) for one start."""
    import extend as E
    from superperm.forest import settle
    from superperm.routes import lay, parse
    from satfin import finish            # PySAT, only when the loop solver stops at its cap
    t0 = time.time()
    count = {"extensions": 0}
    tally, rows = {}, []
    for e in E.candidates([route], L, delta, codes, strip, count):
        r, loops, nodes = settle(e, 7, 0, cap)
        verdict, row = r, None
        if r == "open":
            f = finish(e, "full", seconds, "cadical195")
            verdict = "sat_" + f["result"]
            if f["result"] in ("works", "open"):
                row = dict(start=i, route=e, settle=r, sat=f["result"], sat_seconds=f["seconds"])
                if f["result"] == "works":
                    row.update(loops=f["loops"], string=f["string"])
        elif r == "works":
            row = dict(start=i, route=e, settle=r, loops=[int(x) for x in loops])
        tally[verdict] = tally.get(verdict, 0) + 1
        if row:
            row.update(M=len(lay(e, 7).cycles), rows=len(parse(e)))
            rows.append(row)
    return rows, dict(start=i, summary=tally, extensions=count["extensions"], seconds=round(time.time() - t0, 1))


# The only verdicts for which lay_start writes individual records.
STORED = ("works", "sat_works", "sat_open")
VERDICTS = STORED + ("dead", "sat_dead")


def completed_starts(out: Path, *, extra: bool | None = None, spellings: bool = False) -> set[int]:
    """Read intact start blocks; extra=None for lay_each, bool for lay_other.

    spellings=True distinguishes lay_spellings from ordinary lay_other.

    This validates receipt structure, not the unchanged input file or search parameters.
    """
    done, pending, observed = set(), None, Counter()
    observed_why = Counter()
    if not out.exists():
        return done

    def invalid(line, why):
        raise ValueError(
            f"{out}: line {line}: {why}; not appending. Preserve this file and "
            "rerun into a fresh file or copy only a verified complete prefix to a new output."
        )

    with out.open() as fh:
        for line, text in enumerate(fh, 1):
            if not text.endswith("\n"):
                invalid(line, "interrupted line")
            try:
                row = json.loads(text)
                i = row["start"]
                if type(i) is not int or i < 0:
                    raise ValueError("invalid start")
            except (ValueError, KeyError, TypeError):
                invalid(line, "invalid JSON receipt record")
            if i in done or (pending is not None and pending != i):
                invalid(line, "duplicate completed start or unfinished preceding start")
            if "summary" in row:
                tally = row["summary"]
                if (not isinstance(tally, dict) or set(tally) - set(VERDICTS)
                        or any(type(v) is not int or v < 0 for v in tally.values())
                        or type(row.get("extensions")) is not int
                        or sum(tally.values()) != row["extensions"]
                        or any(observed[k] != tally.get(k, 0) for k in STORED)):
                    invalid(line, "summary disagrees with its result rows or extension total")
                if spellings:
                    classes, read_seconds = row.get("classes"), row.get("read_seconds")
                    if (type(classes) is not int or classes < 1
                            or type(read_seconds) not in (int, float) or not read_seconds >= 0):
                        invalid(line, "missing or invalid class-spelling summary fields")
                elif "classes" in row or "read_seconds" in row:
                    invalid(line, "wrong runner for this receipt")
                if extra is None:
                    if "extra" in row:
                        invalid(line, "wrong runner for this receipt")
                else:
                    if row.get("extra") is not extra:
                        invalid(line, "different or missing --extra mode")
                    by_loops, others = row.get("by_loops"), row.get("others")
                    if (type(by_loops) is not int or not 0 <= by_loops <= row["extensions"]
                            or type(others) is not int or others < 0
                            or (not others and row["extensions"])
                            or (extra and by_loops != row["extensions"])
                            or observed_why["loops"] > by_loops
                            or observed_why["key"] > row["extensions"] - by_loops):
                        invalid(line, "inconsistent alternative-spelling counts")
                done.add(i)
                pending, observed, observed_why = None, Counter(), Counter()
            else:
                verdict = row.get("settle")
                if verdict == "open":
                    verdict = "sat_" + str(row.get("sat"))
                if verdict not in STORED:
                    invalid(line, "unexpected result verdict")
                if extra is not None:
                    why = row.get("why")
                    if why not in ("key", "loops") or (extra and why != "loops"):
                        invalid(line, "unexpected alternative-spelling result kind")
                    observed_why[why] += 1
                elif "why" in row:
                    invalid(line, "wrong runner for this receipt")
                pending = i
                observed[verdict] += 1
    if pending is not None:
        invalid(line, f"start {pending} has no summary")
    return done


def main(argv):
    src, first, last = argv[0], int(argv[1]), int(argv[2])
    L, delta, strip = int(argv[3]), int(argv[4]), int(argv[5])
    cap, seconds, out = int(float(argv[7])), float(argv[8]), argv[9]
    with open(src) as fh:
        starts = [json.loads(x)["route"] for x in fh if x.strip()]
    done = completed_starts(Path(out))
    from chains import join_codes
    codes = join_codes(argv[6])
    with open(out, "a") as fh:
        for i in range(first, min(last, len(starts))):
            if i in done:
                continue
            rows, summ = lay_start(starts[i], L, delta, codes, strip, cap, seconds, i)
            for row in rows:
                fh.write(json.dumps(row) + "\n")
            fh.write(json.dumps(summ) + "\n")
            fh.flush()
            print(i, summ["extensions"], summ["summary"], summ["seconds"], flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
