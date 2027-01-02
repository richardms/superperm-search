"""Gather the strings our experiments found into data/corpus/, with the technique behind each one.

Every source below is a file of strings that some experiment saved.  Each string is checked (every one of the
5,040 permutations is a window of it), put in canonical form (`superperm.corpus.canonical`: the smaller of the
string and its reverse, renamed to start 1234567) and kept once.  A string found by several techniques is
credited to the first source in the list that has it, which is the order of discovery; the others go in
"also_found_by".

usage: gather.py [--project-files DIR] [--public CLONE]
  --project-files DIR   the project's shared folder superperm/, for the few sources that were never in the repository
  --public CLONE        a clone of github.com/superpermutators/superperm; strings it holds are marked "published"
A source that cannot be read (a branch or folder that is not there) is skipped, and what the last run recorded
from it is kept.  Then run families.py, which adds the structure family.

Writes data/corpus/gathered/strings_<length>.txt and data/corpus/index.jsonl (see data/corpus/FIRST_PART.md).
"""
from __future__ import annotations

import argparse
import collections
import gzip
import hashlib
import json
import lzma
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from superperm.corpus import canonical, relabel_from_start  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.perms import all_perms, parse, perm_index_table, window_codes  # noqa: E402
from superperm.routes import build_string, lay, mirror  # noqa: E402

CORPUS = ROOT / "data" / "corpus"
LENGTHS = range(5904, 5911)       # the corpus is for strings near the record; longer ones stay where they are
WORD = re.compile(r"(?<![0-9])[0-7]{5890,5930}(?![0-9])")

# relation: "new" = by the experiment's own note a string not stored before; "near relative" = made by small changes
# from one known string; "re-reading" = the same loops as a stored string with an end read another way
S = collections.namedtuple("S", "id technique issue found relation files")
SOURCES = [
    S("half_refill", "Half of a known string taken out and refilled by an exact search", None, "2026-12-11", "new",
      ["pf:experiments/segments/halfjoin_5907.txt"]),
    S("pantone", "Pantone-type construction rebuilt for seven symbols", None, "2026-12-13", "new",
      ["pf:experiments/pantone7/results/pantone7_5907.txt", "pf:experiments/pantone7/results/fam7.jsonl",
       "pf:experiments/pantone7/results/hk7_b0.jsonl", "pf:experiments/pantone7/results/hk7_b-2.jsonl"]),
    S("symmetric_chains", "Closed chains of rows with exact rotational symmetry, finished with symmetric loops", 48,
      "2026-12-23", "new", ["data/sym_chains/symmetric_strings.jsonl",
                            "data/sym_chains/small_units_all4_m5_v-10.jsonl.gz",
                            "data/sym_chains/small_units_all4_m8_v0.jsonl.gz"]),
    S("annealer_harvest", "Whole-string annealer started from a known string, keeping the good strings it passes", 49,
      "2026-12-23", "near relative", [f"data/tsp_chain/harvest_from_{x}.txt.gz" for x in (5905, 5906, 5907, 5909)]),
    S("record_plus_tail", "Main path of a published 5,905 string with a short tail added, finished with loops", 50,
      "2026-12-23", "new", ["data/between_ends/strings_5906_record_type.jsonl.gz"]),
    S("symmetric_annealer", "Whole-string annealer from nothing, with a symmetry built in", 54, "2026-12-23", "new",
      ["origin/claude/n8-plan-search:experiments/tour_anneal/results/first_runs.jsonl",
       "origin/claude/n8-plan-search:experiments/tour_anneal/results/overnight/n7_tours.jsonl.gz"]),
    S("one_line_rule", "The one-line rule behind Egan's 5,908: each step decided from the current permutation alone", 47,
      "2026-12-24", "new", ["data/rule_finish/strings_5908_by_rule.jsonl"]),
    S("mirror_pairs", "Mirror-symmetric main path finished with loops in mirror pairs", 70, "2026-12-24", "new",
      ["data/mirror_finish/strings_mirror.jsonl"]),
    S("crossing", "Two finishes of one main path crossed", 73, "2026-12-24", "new",
      ["data/cross_finish/strings_new.jsonl.gz"]),
    S("carry_over", "One end of a known main path changed and its finish carried over", 75, "2026-12-24", "re-reading",
      ["data/carry_finish/strings_carry.jsonl.gz"]),
    S("mirror_pairs", "Mirror-symmetric main path finished with loops in mirror pairs", 70, "2026-12-24", "new",
      ["data/mirror_finish/strings_second_pass.jsonl", "data/mirror_finish/strings_later_passes.jsonl",
       "data/mirror_finish/strings_other_joins.jsonl"]),
    S("mirror_pairs_many_orders", "Mirror pairs again, with one or two symbols barred from looping and many random orders",
      86, "2026-12-24", "new", [f"data/mirror_finish/strings_many_orders_{x}.txt.xz"
                                for x in ("corpus_path", "other_paths", "one_3cycle", "three_3cycles")]),
    S("four_loop_flip", "Four loops of a finish exchanged for four others that bring in the same 1-cycles", 86,
      "2026-12-24", "near relative", ["pf:experiments/mirror_finish/many_orders_strings_5907.txt"]),
    S("sat_solver", "SAT solver looking for a finish of a main path in mirror pairs", 82, "2026-12-24", "new",
      ["data/sat_finish/mirror_value10_pairs.jsonl"]),
    S("symmetry_group", "Finishes with a prescribed group of symmetries", 95, "2026-12-24", "new",
      ["data/group_finish/strings_5907.txt.xz"]),
    S("whole_3cycles", "Two whole 3-cycles hung on a mirror-symmetric main path in place of some loops", 112,
      "2026-12-25", "new", ["data/chain_parts/strings.jsonl"]),
    S("whole_3cycles_flip", "Four-loop flips of the strings with two whole 3-cycles", 112, "2026-12-25", "near relative",
      ["data/chain_parts/strings_flips.jsonl"]),
    S("one_change", "Main path of a 5,905 string with one join changed, finished with loops", 112, "2026-12-25",
      "near relative", ["data/chain_parts/strings_one_change_5906.jsonl"]),
    S("crossed_loops", "Two loops that meet the rest in more than one place", 117, "2026-12-25", "new",
      ["data/crossed_loops/strings_n7.jsonl"]),
    S("message_passing", "Loops chosen by message passing (belief propagation) with a beam search", 130, "2026-12-25",
      "new", ["origin/claude/mixed-finish:data/message_passing/strings_n7.jsonl"]),
    # second gathering, 28 December.  New sources go at the end: other data files name gathered strings by line
    S("edge_assembly", "Genetic algorithm: pieces of one known string put into another (edge assembly crossover)", 178,
      "2026-12-26", "near relative", ["data/edge_assembly/new_strings.txt.gz"]),
    S("symbol_reinsert", "One symbol taken out of the record and put back with one copy more", 182, "2026-12-27",
      "near relative", ["data/symbol_reinsert/uphill_strings.jsonl.gz", "data/gap_move_codex/uphill_5906.json"]),
    S("region_walk", "Walk from a known string that re-solves one region after another at equal length or one letter up",
      194, "2026-12-27", "near relative", ["data/region_walk/new_strings_n7.txt"]),
    S("price_walk", "Walk from a published 5,905 by exact re-solves of regions, at a price that pays for fewer rows", 140,
      "2026-12-27", "new", ["data/price_walk/new_strings.txt"]),
    S("price_walk", "Walk from a published 5,905 by exact re-solves of regions, at a price that pays for fewer rows", 226,
      "2026-12-28", "new", ["data/price_walk_harvest/new_strings.txt.xz"]),
    S("forced_hop", "Region of a published 5,905 re-solved so that the symbol that never hops must hop", 233,
      "2026-12-28", "near relative", ["data/forced_hop/new_strings.txt"]),
    S("every_hop_descent", "Exact re-solves one letter shorter around strings of 5,908 in which every symbol hops", 238,
      "2026-12-28", "near relative", ["data/every_hop/new_strings.txt.xz"]),
    S("pantone_price_walk", "Price walk from a Pantone-type string, trading heavy joins for loops", 242, "2026-12-28",
      "new", ["data/empty_middle/new_strings.txt.xz"]),
    S("pantone_kicks", "The Pantone-side price walks taken on by other regions, sideways steps and kicks", 247,
      "2026-12-28", "new", ["data/sideways/new_strings.txt.xz", "data/sideways/sideways_runs.jsonl.gz"]),
    S("price_oscillation", "Price walk that first pays more for loops, then for letters again", 249, "2026-12-28", "new",
      ["data/oscillation/new_strings.txt.xz"]),
]
# issue 73 records how each string was made
HOW = {"crossing": ("crossing", "Two finishes of one main path crossed", "new"),
       "flips": ("four_loop_flip", "Four loops of a finish exchanged for four others that bring in the same 1-cycles",
                "near relative"),
       "complete list": ("complete_list", "Every finish of a main path listed by an exhaustive search", "new"),
       "region": ("freed_region", "Part of a finish freed and every completion listed", "new")}
# the first corpus, made on 6 and 7 December by superperm/corpus.py
BUILDER = ("more_trees", "A solver asked again and again for another set of loops on a known main path")
KNOWN = ("published", "Published by other people; the seed of the first corpus")


def sha(c: str) -> str:
    return hashlib.sha256(c.encode()).hexdigest()[:16]


def is_whole(s: str) -> bool:
    """Is every permutation of the seven symbols a window of s?  Deliberately independent of the package."""
    return set(s) == set("1234567") and len({s[i:i + 7] for i in range(len(s) - 6)
                                             if len(set(s[i:i + 7])) == 7}) == 5040


def content(where: str, project_files: Path | None) -> str | None:
    if where.startswith("pf:"):
        p = project_files / where[3:] if project_files else None
        data = p.read_bytes() if p and p.exists() else None
    elif where.startswith("origin/"):
        r = subprocess.run(["git", "-C", str(ROOT), "show", where], capture_output=True)
        data = r.stdout if r.returncode == 0 else None
    else:
        try:
            data = (ROOT / where).read_bytes()
        except FileNotFoundError:
            return None
    if data is None:
        return None
    data = gzip.decompress(data) if where.endswith(".gz") else lzma.decompress(data) if where.endswith(".xz") else data
    return data.decode()


def words(text: str):
    """(string, the JSON record it stands in or {}) for every string of seven symbols in a file."""
    for line in text.splitlines():
        found = WORD.findall(line)
        if not found:
            continue
        r = json.loads(line) if line.startswith("{") else {}
        for w in found:
            if "0" in w:                                            # symbols 0 to 6
                w = w.translate(str.maketrans("0123456", "1234567"))
            yield w, r


def shorter_spelling(c: str) -> str | None:
    """The canonical form of the shorter string that visits the permutations in the order of c, or None.

    An order (of first visits, read from either end) spells its string tightly when each step overlaps as far as it
    can.  A string that is longer than that is only a loose spelling of the shorter one."""
    best = c
    for w in (c, c[::-1]):
        order = list(dict.fromkeys(p for i in range(len(w) - 6) if len(set(p := w[i:i + 7])) == 7))
        text = order[0] + "".join(b[7 - next(k for k in range(1, 8) if a[k:] == b[:7 - k]):]
                                  for a, b in zip(order, order[1:]))
        best = min(best, text, key=len)
    return canonical(best) if len(best) < len(c) else None


def main_path_of(s: str):
    """(main path, loops) read off a string that is a main path with loops, or None.

    Follows the string from its first permutation: a whole 2-cycle (all six two-letter steps) is a loop, and the
    rest is the main path.  Every kind of join is read.  Where a join passes a permutation that the string also
    visits elsewhere, the first visits are tried, then the last ones.  Checked by building the string again."""
    for w in (relabel_from_start(s), relabel_from_start(s[::-1])):
        idx = perm_index_table(7)[window_codes(parse(w, 7), 7)]
        for order in visits(idx[idx >= 0].tolist()):
            got = follow(order, loops_of(w), w)
            if got:
                return got
    return None


def visits(every: list[int]) -> list[list[int]]:
    """The visits of a string with each permutation once: the first of every one, and the last if that differs."""
    first, last = list(dict.fromkeys(every)), list(dict.fromkeys(every[::-1]))[::-1]
    return [first] if first == last else [first, last]


def follow(order: list[int], loops: list[int], w: str):
    """(main path, loops) if this order of the permutations is a main path with these loops that spells w."""
    t, n, whole = tables(7), 7, set(loops)
    perms = all_perms(n)
    w2, w1_inv, tc = (np.asarray(x) for x in (t.w2, t.w1_inv, t.tc))
    if order[0] != 0:
        return None
    nxt = dict(zip(order, order[1:]))
    text, entry, d = "", 0, 1
    for _ in range(t.n_cycles + 1):
        x = int(w1_inv[entry])
        b = nxt.get(x)
        if b is None:
            text += str(d)
            break
        if b == w2[x] and int(tc[x]) not in whole:
            d, entry = d + 1, b
            continue
        a, c = perms[x].tolist(), perms[b].tolist()
        k = next(k for k in range(1, 8) if a[k:] == c[:7 - k])
        if k < 3:
            return None
        code = "".join(str(a.index(q) + 1) for q in c[7 - k:])
        text, d, entry = text + str(d) + ("" if code == "321" else f"[{code}]"), 1, b
    else:
        return None
    return (text, loops) if spells(text, loops, w) else None


def spells(text: str, loops, w: str) -> bool:
    """Does this main path with these loops give exactly the string w (which starts 1234567)?"""
    try:
        return build_string(text, loops, 7, 0) == w
    except (ValueError, KeyError):
        return False


def agrees(text: str, s: str) -> bool:
    """Is the string this main path (as an experiment recorded it) with loops?"""
    return any(spells(text, loops_of(w), w) for w in (relabel_from_start(s), relabel_from_start(s[::-1])))


def loops_of(w: str) -> list[int]:
    t = tables(7)
    idx = perm_index_table(7)[window_codes(parse(w, 7), 7)]
    pos = np.flatnonzero(idx >= 0)
    two = idx[pos][:-1][np.diff(pos) == 2]
    return np.flatnonzero(np.bincount(np.asarray(t.tc)[two], minlength=t.n_two_cycles) == 6).tolist()


def rows_and_value(text: str) -> tuple[int, int]:
    k = lay(text, 7, 0)
    joins = re.findall(r"\[(\d+)\]", text)
    return len(k.rows), len(k.cycles) - 5 * len(k.rows) - 5 * sum(len(j) - 3 for j in joins)


def published(clone: Path) -> dict[str, str]:
    out = {}
    for p in sorted((clone / "superpermutations" / "7").rglob("*.txt")):
        for w, _ in words(p.read_text()):
            out.setdefault(canonical(w), str(p.relative_to(clone)))
    for p in sorted((clone / "superpermutations" / "7").rglob("*.zip")):    # most of the published 5,907s
        with zipfile.ZipFile(p) as z:
            for member in sorted(z.namelist()):
                for w, _ in words(z.read(member).decode("latin-1")):
                    out.setdefault(canonical(w), str(p.relative_to(clone)))
    return out


def ninety_eight() -> set[str]:
    """Fingerprints of the 98 published strings of 5,905 (all of them, also those not in data/known)."""
    return set(lines(ROOT / "data/cross_finish/strings_5905_reached.txt"))


def lines(path) -> list[str]:
    return [x.split()[0] for x in open(path) if x.strip()]


def first_corpus() -> list[dict]:
    """Index entries for data/corpus/first_corpus/strings_<length>.txt, whose main paths stand in corpus.jsonl."""
    egan = {canonical(w) for f in ("egan_7_5906_all83.txt", "5907-jupiter.txt", "5908-egan.txt",
                                   "5912-derived-from-872.txt") for w in lines(ROOT / "data/known" / f)}
    egan |= {canonical(w) for f in (ROOT / "data/known/5905").glob("*.txt") for w in lines(f)}
    late = ninety_eight()
    records = collections.defaultdict(list)
    for x in open(CORPUS / "first_corpus/corpus.jsonl"):
        r = json.loads(x)
        records[r["length"]].append(r)
    out = []
    for f in sorted(CORPUS.glob("first_corpus/strings_*.txt")):
        ws = lines(f)
        rs = records[len(ws[0])]
        assert len(ws) == len(rs)                                   # written together, in the same order
        for i, (w, r) in enumerate(zip(ws, rs), 1):
            c = canonical(w)
            tech, words_ = KNOWN if r.get("source") == "known" or c in egan else BUILDER
            out.append(dict(sha=sha(c), length=len(w), file=f"first_corpus/{f.name}", line=i, technique=tech,
                            how=words_, issue=None, found="2026-12-07",
                            relation="published" if tech == KNOWN[0] else "near relative",
                            **({"published_as": "one of the 98 published strings of 5,905"} if sha(c) in late else
                               {"published_as": "data/known"} if c in egan else {}), main_path=r["kernel"].replace("-", "[4321]"), string=c))
    return out


def gather(project_files, public) -> tuple[list[dict], collections.Counter]:
    first = first_corpus()
    old = {e["string"]: e for e in read_index() if e["file"].startswith("gathered/")}
    skip = {e["string"] for e in first}
    for f in [*(ROOT / "data/known/5905").glob("*.txt"), *(ROOT / "data/known").glob("*.txt")]:
        skip |= {canonical(w) for w in lines(f)}
    # Keep the first discovery even if its source has been removed and a later
    # source now supplies the same string. Later hits add technique credits.
    active = {name.replace("pf:", "project files: ") for s in SOURCES for name in s.files}
    new = {c: e.copy() for c, e in old.items() if c not in skip and e["source"] not in active}
    tally = collections.Counter()
    for s in SOURCES:
        for name in s.files:
            text = content(name, project_files)
            if text is None:
                print("not here, last run's strings kept:", name)
            for w, r in words(text or ""):
                tally["read"] += 1
                if not is_whole(w):
                    raise SystemExit(f"{name}: a string of {len(w)} is not a superpermutation")
                c = canonical(w)
                if len(c) not in LENGTHS:
                    tally["longer than 5,910"] += 1
                elif c in skip:
                    tally["already in the corpus or data/known"] += 1
                else:
                    tech, how, rel = s.id, s.technique, s.relation
                    if s.id == "crossing":
                        tech, how, rel = HOW[r["how"]]
                    if c in new:
                        tally["found again"] += 1
                        if tech != new[c]["technique"] and tech not in new[c].setdefault("also_found_by", []):
                            new[c]["also_found_by"].append(tech)
                        continue
                    new[c] = dict(sha=sha(c), length=len(c), technique=tech, how=how, issue=s.issue, found=s.found,
                                  relation=rel, source=name.replace("pf:", "project files: "),
                                  main_path=r.get("main_path") or r.get("route"), string=c)
                    if "chain" in r and "chain_starts" in r:
                        new[c]["whole_3cycles"] = len(r["chain_starts"])
            # A rerun may omit strings now known through this very corpus.
            # Restore them before later sources can take discovery credit.
            for c, e in old.items():
                if c not in skip and e["source"] == name.replace("pf:", "project files: "):
                    new.setdefault(c, e.copy())
    for c, e in old.items():
        if c in skip:
            continue
        for tech in [e["technique"], *e.get("also_found_by", [])]:
            if tech != new[c]["technique"] and tech not in new[c].setdefault("also_found_by", []):
                new[c]["also_found_by"].append(tech)
    for c, e in new.items():
        if short := shorter_spelling(c):
            e["loose_form_of"] = sha(short)
            if e["relation"] == "new":                              # nothing new in a longer spelling
                e["relation"] = "near relative"
        e["tree"] = bool(e["main_path"]) and agrees(e["main_path"], c)
        if not e["tree"] and (got := main_path_of(c)):
            e["main_path"], e["tree"] = got[0], True
        if public and c in public:
            e["published_as"] = public[c]
        elif not public and c in old and "published_as" in old[c]:
            e["published_as"] = old[c]["published_as"]
        elif e["sha"] in ninety_eight():
            e["published_as"] = "one of the 98 published strings of 5,905"
    # Preserve the existing line order within a length, even when a source is
    # re-read in a different order or gains more words. Only new words use
    # discovery order; removing old entries via skip can still compact a file.
    def line_order(e):
        c = e["string"]
        return e["length"], c not in old, old[c]["line"] if c in old else 0

    entries = sorted(new.values(), key=line_order)
    at = collections.Counter()
    for e in entries:
        at[e["length"]] += 1
        e.update(file=f"gathered/strings_{e['length']}.txt", line=at[e["length"]])
    for e in first:
        e["tree"] = True
    for e in first + entries:
        if e["main_path"]:
            e["main_path"] = min(e["main_path"], mirror(e["main_path"]))
            e["rows"], e["value"] = rows_and_value(e["main_path"])
    return first + entries, tally


KEYS = ("sha", "length", "file", "line", "technique", "how", "issue", "found", "relation", "loose_form_of", "also_found_by",
        "published_as", "family", "main_path", "rows", "value", "tree", "whole_3cycles", "source")


def read_index() -> list[dict]:
    """The index with each entry's string."""
    path = CORPUS / "index.jsonl"
    if not path.exists():
        return []
    files, out = {}, []
    for x in open(path):
        e = json.loads(x)
        ws = files.setdefault(e["file"], None) or lines(CORPUS / e["file"])
        files[e["file"]] = ws
        e["string"] = canonical(ws[e["line"] - 1])
        out.append(e)
    return out


def write_index(entries) -> None:
    with open(CORPUS / "index.jsonl", "w") as f:
        for e in entries:
            f.write(json.dumps({k: e[k] for k in KEYS if k in e}) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--project-files", type=Path)
    ap.add_argument("--public", type=Path)
    a = ap.parse_args()
    entries, tally = gather(a.project_files, published(a.public) if a.public else None)
    (CORPUS / "gathered").mkdir(exist_ok=True)
    for n in sorted({e["length"] for e in entries if e["file"].startswith("gathered/")}):
        with open(CORPUS / f"gathered/strings_{n}.txt", "w") as f:
            f.writelines(e["string"] + "\n" for e in entries if e["file"] == f"gathered/strings_{n}.txt")
    write_index(entries)
    print(dict(tally))
    g = [e for e in entries if e["file"].startswith("gathered/")]
    print(len(g), "gathered:", dict(collections.Counter(e["length"] for e in g)))
    for k, v in collections.Counter((e["technique"], e["length"]) for e in g).items():
        print(*k, v)
    print("main path read", sum(e["tree"] for e in g), "published", sum("published_as" in e for e in g))
