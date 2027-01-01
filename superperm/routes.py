"""Routes for the route networks: one notation for kernels (n=6, n=7) and main paths, with exact checks.

A route is a list of rows. A row is 1 to n-1 consecutive 1-cycles of one 2-cycle. Rows are joined by a
step of 3 or more letters. Text form, the same as in docs/n7_restrictions: a digit for each row, and
after it the join in brackets unless it is the ordinary one, 321. "664[312]5[4321]6" has four rows.
Join code c1c2..cw: drop the first w letters of the permutation, then append dropped letters number
c1, c2, ..., cw. So 321 takes abcdefg to defgcba.

Three kinds of piece finish a route:
  loop     a whole 2-cycle, n-1 1-cycles ("pure loop" in the notes)
  support  n=7 only: the 30 1-cycles that put five fixed letters in one circular order
  companion n=7 only: one fixed closed route
A route is placed by the permutation it is ENTERED at. The notes in docs/n7_restrictions write the first
row's exit instead: their start mark 1234567 is entry 2345671 here (`entry_of_mark`).
A finished route is a tree: joining each piece to the 1-cycles it visits leaves no gap and no closed cycle.
"""
from __future__ import annotations

import gzip
import itertools
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from .evaluator import is_superpermutation
from .kernel import tables
from .perms import all_perms, perm_index_table
from .route import route_to_string

ROW = re.compile(r"([1-6])(?:\[([1-7]{3,6})\])?")
FROM_MARKS = {"": "321", "-": "4321", "~": "312", "=": "4312", "<": "132", ">": "213", "^": "231"}


def parse(text: str) -> list[tuple[int, str]]:
    """'664[312]5' -> [(6, '321'), (6, '321'), (4, '312'), (5, '')]. The last join is '' unless written."""
    rows = [(int(d), j or "321") for d, j in ROW.findall(text)]
    if unparse(rows) != text and unparse(rows[:-1] + [(rows[-1][0], "")]) != text:
        raise ValueError(f"not a route: {text!r}")
    return rows if text.endswith("]") else rows[:-1] + [(rows[-1][0], "")]


def unparse(rows) -> str:
    return "".join(f"{d}" if j in ("", "321") else f"{d}[{j}]" for d, j in rows)


def from_marks(text: str) -> str:
    """The kernel searches' one-character joint marks (- ~ = < > ^) in this notation."""
    return "".join(d if m == "" else f"{d}[{FROM_MARKS[m]}]" for d, m in re.findall(r"([1-6])([-~=<>^]?)", text))


@lru_cache(maxsize=None)
def _perm(n: int):
    return all_perms(n).astype(np.int64), n ** np.arange(n - 1, -1, -1, dtype=np.int64), perm_index_table(n)


@lru_cache(maxsize=None)
def join_table(n: int, code: str) -> np.ndarray:
    """Successor of every permutation under one join."""
    w = len(code)
    if sorted(code) != [str(i) for i in range(1, w + 1)]:
        raise ValueError(f"not a join code: {code}")
    perms, place, index = _perm(n)
    return index[np.concatenate([perms[:, w:], perms[:, [int(c) - 1 for c in code]]], axis=1) @ place]


@lru_cache(maxsize=None)
def _mirror_code(code: str) -> str:
    """The join seen when the string is read backwards."""
    n = 7
    perms, _, index = _perm(n)
    a = 0
    b = int(join_table(n, code)[a])
    x, y = int(perm_id(tuple(perms[b][::-1]), n)), int(perm_id(tuple(perms[a][::-1]), n))
    w = len(code)
    for c in itertools.permutations("1234567"[:w]):
        if int(join_table(n, "".join(c))[x]) == y:
            return "".join(c)
    raise AssertionError(code)


def mirror(text: str) -> str:
    """The same route read backwards."""
    rows = parse(text)
    joins = [_mirror_code(j) for _, j in rows[:-1]][::-1] + [""]
    return unparse(list(zip([d for d, _ in rows][::-1], joins)))


def perm_id(p, n: int) -> int:
    """Number of a permutation given as symbols in the table's own numbering or as a string like '1234567'."""
    perms, place, index = _perm(n)
    if isinstance(p, str):
        p = [int(c) - 1 + int(perms.min()) for c in p]
    return int(index[np.asarray(p, dtype=np.int64) @ place])


def entry_of_mark(mark: str) -> str:
    return mark[1:] + mark[0]


COMPANION_START = entry_of_mark("1234567")


@dataclass
class Laid:
    n: int
    start: int
    end: int
    rows: list            # per row: the list of its 1-cycles
    entries: list         # per row: the permutation it is entered at
    cycles: list          # every 1-cycle in order
    exits2: list          # permutations left by a 2-letter step
    joins: dict           # permutation left by a join -> next permutation
    score: int
    closes: bool

    @property
    def forbidden(self) -> set:
        """2-cycles whose edges the route itself uses in part."""
        tc = tables(self.n).tc
        return {int(tc[p]) for p in [*self.exits2, *self.joins, self.end]}


@lru_cache(maxsize=None)
def _steps(n: int) -> tuple:
    """1-cycles and successors as plain lists: reading one entry is several times faster than from an array."""
    t = tables(n)
    return tuple(np.asarray(x).tolist() for x in (t.cyc, t.w1_inv, t.w2))


@lru_cache(maxsize=None)
def _join_list(n: int, code: str) -> list:
    return join_table(n, code).tolist()


def lay(text: str, n: int = 7, start: int | str = 0) -> Laid | None:
    """Place a route on the graph. None if it visits a 1-cycle twice."""
    cyc, w1_inv, w2 = _steps(n)
    e = perm_id(start, n) if isinstance(start, str) else int(start)
    first, seen = e, set()
    rows, entries, cycles, exits2, joins, extra = [], [], [], [], {}, 0
    x = e
    parsed = parse(text)
    for d, j in parsed:
        entries.append(e)
        row = []
        for q in range(d):
            c = cyc[e]
            if c in seen:
                return None
            seen.add(c)
            row.append(c)
            x = w1_inv[e]
            if q < d - 1:
                exits2.append(x)
                e = w2[x]
        rows.append(row)
        cycles += row
        if j:
            e = _join_list(n, j)[x]
            joins[x] = e
            extra += len(j) - 3
    closes = _join_list(n, "321")[x] == first if not parsed[-1][1] else e == first
    return Laid(n, first, x, rows, entries, cycles, exits2, joins, len(cycles) - (n - 2) * (len(rows) + extra), closes)


def build_string(text: str, loops, n: int = 7, start: int | str = 0) -> str | None:
    """The string made by a kernel and whole 2-cycles, or None if they do not visit every permutation once."""
    t, k = tables(n), lay(text, n, start)
    loops = sorted({int(x) for x in loops})
    if k is None or set(loops) & k.forbidden:
        return None
    nxt = t.w1.copy()
    for q in loops:
        nxt[t.tc_exits[q]] = t.w2[t.tc_exits[q]]
    nxt[k.exits2] = t.w2[k.exits2]
    for a, b in k.joins.items():
        nxt[a] = b
    nxt = nxt.tolist()
    route, seen, cur = [], bytearray(t.n_perms), k.start
    while not seen[cur]:
        seen[cur] = 1
        route.append(cur)
        if cur == k.end:
            break
        cur = nxt[cur]
    if len(route) != t.n_perms:
        return None
    s = route_to_string(np.array(route), n)
    return s if is_superpermutation(s, n) else None


def length_if_finished(score: int, n: int) -> int:
    """Length of the string when a kernel of this score is finished with loops alone."""
    base = {6: 873, 7: 5908}
    return base[n] - score // (n - 2)


@lru_cache(maxsize=1)
def supports() -> tuple[frozenset, ...]:
    """The 504 complete supports of n=7 as sets of 1-cycles."""
    t = tables(7)
    perms = _perm(7)[0]
    found = {}
    for p in range(t.n_perms):
        for gone in itertools.combinations(range(int(perms.min()), int(perms.min()) + 7), 2):
            rest = [int(s) for s in perms[p] if s not in gone]
            i = rest.index(min(rest))
            found.setdefault((gone, tuple(rest[i:] + rest[:i])), set()).add(int(t.cyc[p]))
    return tuple(frozenset(found[k]) for k in sorted(found))


@lru_cache(maxsize=None)
def pieces(n: int, with_supports: bool) -> np.ndarray:
    """(pieces, 1-cycles) 0/1 matrix: the supports first if asked for, then every loop."""
    t = tables(n)
    sets = (list(supports()) if with_supports else []) + [set(map(int, m)) for m in t.tc_cycles]
    inc = np.zeros((len(sets), t.n_cycles), dtype=np.int32)
    for i, s in enumerate(sets):
        inc[i, sorted(s)] = 1
    return inc


def rank_bound(text: str, n: int, start, companion: str | None, u: int, B: int, seconds: float = 20.0):
    """Proved lower bound on the cycles that ANY choice of u supports and B loops closes with this route
    (and companion). 0 says nothing; 1 or more proves that no choice finishes the route.

    For a piece P, w(P) = the cycles it closes with the fixed route alone. W = a largest set of 1-cycles off
    the route such that each P holds at most 1 + w(P) of them. The bound is ceil((|W| - u - B) / 2).
    Any valid W gives a true bound, so stopping the solver early is safe. Returns (bound, |W|)."""
    from ortools.sat.python import cp_model
    k = lay(text, n, start)
    mv = np.zeros(tables(n).n_cycles, dtype=np.int32)
    mv[k.cycles] = 1
    kv = np.zeros_like(mv)
    if companion:
        kv[lay(companion, n, COMPANION_START).cycles] = 1
    inc = pieces(n, u > 0)
    if (mv & kv).any():
        assert int((mv & kv).sum()) == 1
        w = np.maximum(inc @ (mv | kv) - 1, 0)
    else:
        w = np.maximum(inc @ mv - 1, 0) + np.maximum(inc @ kv - 1, 0)
    off = np.flatnonzero((mv + kv) == 0)
    m = cp_model.CpModel()
    x = {int(c): m.NewBoolVar("") for c in off}
    for i in range(len(inc)):
        inside = [x[int(c)] for c in np.flatnonzero(inc[i]) if int(c) in x]
        if len(inside) > 1 + int(w[i]):
            m.Add(sum(inside) <= 1 + int(w[i]))
    m.Maximize(sum(x.values()))
    s = cp_model.CpSolver()
    s.parameters.max_time_in_seconds, s.parameters.num_workers = seconds, 1
    if s.Solve(m) not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return 0, 0
    size = int(round(s.ObjectiveValue()))
    return max(0, -(-(size - u - B) // 2)), size


# ---------------------------------------------------------------- the training set

def read(path) -> list[dict]:
    with gzip.open(path, "rt") as f:
        return [json.loads(line) for line in f]


def cut_rows(text: str, i: int, j: int) -> tuple[str, str, str]:
    """Take rows i..j-1 out: (rows before, the rows taken out, rows after). Joins that touch the gap go with it."""
    rows = parse(text)
    before, gap, after = rows[:i], rows[max(i - 1, 0):j], rows[j:]
    if before:
        before = before[:-1] + [(before[-1][0], "")]
    return unparse(before), unparse(rows[i:j]), unparse(after)


def gap_fits(text: str, i: int, j: int, new_rows, n: int, start=0) -> bool:
    """Do these rows fill the gap: right landing place, no 1-cycle twice, score not lower?
    new_rows: list of (length, join leaving it), with the join INTO the gap first as (0, join)."""
    rows = parse(text)
    head = rows[:i]
    if head:
        head = head[:-1] + [(head[-1][0], new_rows[0][1])]
    full = unparse(head + list(new_rows[1:]) + rows[j:])
    a, b = lay(text, n, start), lay(full, n, start)
    if b is None or b.score < a.score:
        return False
    return j == len(rows) or b.entries[i + len(new_rows) - 1] == a.entries[j]
