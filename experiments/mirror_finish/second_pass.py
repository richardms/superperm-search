"""Collect later passes of the mirror search (other random orders, higher limits) into files of their own.

usage: second_pass.py [--flips] OUT_STRINGS.jsonl OUT_VERDICTS.jsonl.gz RESULTS.jsonl [MORE.jsonl ...]
       --flips: also apply the four-loop flip of issue 73 to every new string of 5,906 (`found_by`: flip)
       a result file may be given as FILE:CAP to take only its records with that limit on steps, or as
       FILE:works to take only its working cases (runs with further random orders on paths known to work)

Strings: every working case, checked again; `known_before` = stored anywhere under data/ before this pass
(strings_mirror.jsonl of the first pass included).  For each string the structure census (issue 77) says how
far it is from the nearest stored structure: `walked`, `apart`, `nearest_source`, `nearest_length`.
Verdicts: the last verdict of every (main path, barred symbols) of the given files.
"""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "experiments" / "structure_census"))
sys.path.insert(0, str(ROOT))
from collect import stored  # noqa: E402
from finish import renamed  # noqa: E402
from nearest import nearest  # noqa: E402
from superperm.corpus import canonical  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.routes import lay  # noqa: E402


def records(spec: str):
    path, _, cap = spec.partition(":")
    for line in open(path):
        r = json.loads(line)
        if cap == "works":
            if r.get("result") == "works":
                yield r
        elif not cap or r.get("cap") == int(float(cap)):
            yield r


if __name__ == "__main__":
    flips = "--flips" in sys.argv
    if flips:
        sys.argv.remove("--flips")
    out, out_v = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    known = stored(skip={out})
    for line in open(ROOT / "data" / "mirror_finish" / "strings_mirror.jsonl"):
        known.add(canonical(json.loads(line)["string"]))
    seen, rows, verdicts = set(), [], {}
    for spec in sys.argv[3:]:
        for r in records(spec):
            still = r.get("still") or []
            still = [still] if isinstance(still, int) else sorted(still)
            key = (r["route"], tuple(still))
            old = verdicts.get(key)
            if old is None or old["result"] == "open" or r["result"] == "works":
                verdicts[key] = dict(route=r["route"], never_hop=still, result=r["result"], steps=r["nodes"],
                                     limit=r.get("cap"))
            if r.get("result") != "works":
                continue
            w = r["string"]
            c = canonical(w)
            if c in seen:
                continue
            seen.add(c)
            assert is_superpermutation(w, 7) and len(w) == r["length"]
            L = lay(r["route"], 7, 0)
            rows.append(dict(length=len(w), route=r["route"], rows=len(L.rows), value=L.score, never_hop=still,
                             mirror=renamed(w) == renamed(w[::-1]), known_before=c in known, steps=r["nodes"],
                             loops=sorted(r["loops"]), string=w))
    for r in rows:
        r["found_by"] = "mirror search"
    if flips:
        # the four-loop flip of issue 73 on every new string of 5,906: further finishes of the same main paths
        sys.path.insert(0, str(ROOT / "experiments" / "cross_finish"))
        from cross import MainPath
        from flips import close_flips
        by_path = {}
        for r in rows:
            if r["length"] == 5906 and not r["known_before"]:
                by_path.setdefault(r["route"], []).append(r)
        for text, rs in by_path.items():
            P = MainPath(text)
            for loops in close_flips(P, [r["loops"] for r in rs]):
                w = P.string(sorted(loops))
                c = canonical(w)
                if c in seen:
                    continue
                seen.add(c)
                assert is_superpermutation(w, 7)
                rows.append(dict(length=len(w), route=text, rows=rs[0]["rows"], value=rs[0]["value"], never_hop=[],
                                 mirror=renamed(w) == renamed(w[::-1]), known_before=c in known, steps=0,
                                 loops=sorted(int(q) for q in loops), string=w, found_by="flip"))
    rows.sort(key=lambda r: (r["length"], r["rows"], r["route"], r["never_hop"], r["found_by"] != "mirror search", r["steps"]))
    for r, d in zip(rows, nearest([r["string"] for r in rows])):
        r.update(walked=d["walked"], apart=d["apart"], nearest_source=d["nearest_source"],
                 nearest_length=d["nearest_length"])
        r["string"] = r.pop("string")           # keep the string last
    with open(out, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    with gzip.open(out_v, "wt") as f:
        for key in sorted(verdicts):
            f.write(json.dumps(verdicts[key]) + "\n")
    by = {}
    for r in rows:
        by.setdefault(r["length"], []).append(r)
    for length, rs in sorted(by.items()):
        new = [r for r in rs if not r["known_before"]]
        print(length, "| strings", len(rs), "| by flip", sum(r["found_by"] == "flip" for r in rs), "| new", len(new),
              "| main paths", len({r["route"] for r in rs}),
              "| own mirror image", sum(r["mirror"] for r in rs),
              "| apart from the nearest stored structure:", sorted(r["apart"] for r in new))
    tally = {}
    for v in verdicts.values():
        k = (len(v["never_hop"]), v["result"])
        tally[k] = tally.get(k, 0) + 1
    print("verdicts (barred symbols, result):", dict(sorted(tally.items())))
