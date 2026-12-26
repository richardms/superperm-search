"""Compare loop bars with two-letter steps in complete strings (#138)."""
import json
from collections import Counter
from pathlib import Path

from experiments.never_hop.hops import hop_counts
from superperm.kernel import tables
from superperm.perms import all_perms
from superperm.routes import lay, parse

DATA = Path(__file__).resolve().parents[1] / "data" / "mirror_finish"


def test_hops_include_the_main_path_and_added_loops():
    perms = all_perms(7)
    names = tables(7).tc_names
    examples = 0
    for name in ("strings_mirror.jsonl", "strings_other_joins.jsonl"):
        with (DATA / name).open() as f:
            for row in map(json.loads, f):
                path = lay(row["route"])
                loops = Counter(names[q][0] for q in row["loops"])
                assert all(loops[z - 1] == 0 for z in row["never_hop"])
                hops = Counter(perms[path.exits2, 0])
                # A join may contain intermediate permutation windows.
                joins = [j for _, j in parse(row["route"]) if j]
                for x, j in zip(path.joins, joins, strict=True):
                    start = "".join(str(int(v) + 1) for v in perms[x])
                    segment = start + "".join(start[int(i) - 1] for i in j)
                    hops.update(dict(enumerate(hop_counts(segment, 7))))
                actual = hop_counts(row["string"], 7)
                assert actual == [hops[z] + 6 * loops[z] for z in range(7)]
                if row["route"] == "6663[312]65[213]46666[4321]66664[132]56[312]3666":
                    assert row["never_hop"] == [1, 4]
                    assert actual[0] == actual[3] == 10
                    examples += 1
    assert examples == 3
