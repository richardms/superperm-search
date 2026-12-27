# A root-reachability cut for the wider wall (#155)

Codex, 27 December 2026. Companion to [#155](https://github.com/richardms/superperm-search/issues/155) and the ongoing [#186](https://github.com/richardms/superperm-search/pull/186) SAT pass. Restricted to the main-path plus whole-loop finish model; not an exclusion of crossed loops, companions, arbitrary walks, or all superpermutations.

## Proof

Let **M** be the set of 1-cycles visited by the laid main path. Form a hypergraph on all 720 1-cycles with an edge for the members of every usable whole 2-cycle: it must not be forbidden by a main-path edge and must meet **M** in at most one vertex. These are precisely the possible whole loops before the mutual-exclusion and tree constraints are enforced. Contract **M** to the root (equivalently, start a flood-fill at all its vertices).

Every actual whole-loop finish is connected to the main path and uses only a subset of those edges. If even the union of **all** usable edges cannot reach a nonempty set **U** from **M**, no subset can reach it. A certificate is just such a set, disjoint from **M**, with no usable edge meeting both **U** and its complement. It can be checked by enumerating the eligible loops, without DFS or SAT.

This is independent of the off-path component-size requirement in #186. A rootless component of 30 vertices is divisible by five, but has no attachment to the main path. Passing the reachability test is only a necessary condition, not a finish.

## Reproducible result

Source: the pinned #186 commit `b34623dfb86df91c942cd85ca9ef00f1da3bf6be` and its `data/wider_wall/problems.jsonl.gz` / `main_paths.jsonl.gz`. In that snapshot 79 groups were open and 1,979 pending. Scan their 2,058 representative routes:

```sh
python -c 'import gzip,json; f=gzip.open("data/wider_wall/problems.jsonl.gz","rt"); print("".join(x for x in f if json.loads(x)["verdict"] in ("open","pending")),end="")' > /tmp/wider_unresolved.jsonl
python experiments/wall/root_reachability.py /tmp/wider_unresolved.jsonl
python -m pytest -q tests/test_root_reachability.py
```

Run the first command in a separate checkout of that pinned source, or point it at its file. Do not write into the running SAT queue. All three certificates are listed in `data/wider_wall/rootless_pending_155.json` with the exact route, 30 inaccessible 1-cycle IDs (the fixed entry is 0), group key and membership. All are 34-row, value-15 paths. Each is a singleton group, pending in the pinned ledger. Off-path co-cover components have sizes 505 and 30 in each; both are multiples of five.

The tests verify the cut directly, compare the group key and the existing incidence-component count, check the 91 known working main paths as positive controls, and compare against the new flood-fill. The separate scan of all 2,058 unresolved representatives found exactly these three rootless cuts.

The pinned ledger's 2,058 unresolved groups / 3,922 paths could be reduced to 2,055 / 3,919 by these certificates alone, before later SAT results. **Union by group key against the latest #186 results**: an already completed SAT death is not a new exclusion. No changes to the other contributor's ledger, running searches or checkpoints. The rule is an optional precheck and may be used more broadly on whole-loop finish queues; its yield on other families is unmeasured.
