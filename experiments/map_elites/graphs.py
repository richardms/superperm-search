"""Count equivalent fixed-path completion problems. No search or network access."""

import collections
import functools
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import verify as v
from replay import canonical, mirror, order_key, results


def signature(route):
    """Like every_path/loop_groups.py, with the local graph numbering."""
    marked, banned, _ = v.check(0, 144, 0, route, 20, 20, positive=False)
    usable = frozenset(
        q for q, arc in enumerate(v.arcs) if q not in banned and len(marked.intersection(arc)) <= 1
    )
    # Compare exact masks, including zero bits. Bit zero comes first.
    return (
        20,
        bytes(i in marked for i in range(720)),
        bytes(i in usable for i in range(840)),
    )


@functools.lru_cache(maxsize=None)
def graph_key(route):
    return min(signature(route), signature(mirror(route)))


def history():
    counts = collections.Counter()
    for item in results(ROOT / "evidence" / "followup.jsonl.gz"):
        for lane in item["lanes"]:
            for _, _, hits in lane["cases"]:
                counts.update(map(canonical, hits))
    order_counts, graph_counts = collections.Counter(), collections.Counter()
    for route, n in counts.items():
        order_counts[order_key(route)] += n
        graph_counts[graph_key(route)] += n
    return counts, order_counts, graph_counts


def recount():
    counts, orders, graphs = history()
    pilot = json.loads((ROOT / "evidence" / "pilot.json").read_bytes())
    previous = {graph_key(canonical(s)) for s in pilot["exact"]}
    by_order = collections.defaultdict(set)
    by_graph = collections.defaultdict(set)
    for route in counts:
        o, g = order_key(route), graph_key(route)
        by_order[o].add(g)
        by_graph[g].add(o)
    return dict(
        occurrences=sum(counts.values()),
        spellings=len(counts),
        orders=len(orders),
        graphs=len(graphs),
        shared_graphs=sum(len(v) > 1 for v in by_graph.values()),
        split_orders=sum(len(v) > 1 for v in by_order.values()),
        pilot_graphs=len(previous),
        rediscovered=len(previous & graphs.keys()),
        additional=len(graphs.keys() - previous),
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    print(json.dumps(recount(), sort_keys=True))
