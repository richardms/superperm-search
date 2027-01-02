"""The packed part of data/corpus: one file of strings for each technique, for any number of symbols.

data/corpus/n<symbols>/<technique>.txt.lzma holds the strings, one a line, in canonical form
(`superperm.corpus.canonical`: the smaller of the string and its reverse, renamed to start 1234567...).
A string of eleven symbols has 44 million letters, so <technique>.detour.lzma holds the steps of the strings instead, in
the Detour format of the Superpermutation Almanac (see `undetour`), one string after the other. Newer files of ten
symbols do the same: 1,500 bytes a string, where the letters take about 60,000.
data/corpus/n<symbols>/<technique>.tsv.lzma has a line for each of them, in the same order: name (first 16 digits of
the SHA-256 of the string), length, M, loose_form_of, published_as (`-` for nothing).
data/corpus/collections.json lists the files with their technique, issue, date, counts and SHA-256.

The suffix is .lzma and not .xz on purpose.  Many data tests read every .xz, .gz and text file under data/ to see that
their strings are stored nowhere else; 300,000 more strings would add hours to them.  `lzma.open` and `xz -d` read both.

read:   from bulk import strings            for each (technique, string) of n symbols: strings(7), strings(8, ["..."])
usage:  bulk.py list                        what is there
        bulk.py show N TECHNIQUE            the strings on standard output
        bulk.py length L                    every string of L letters in the whole corpus, the first part included
        bulk.py check [N]                   check every string again (all permutations, canonical, named, no doubles)
        bulk.py build --files DIR [--public TSV]
                                            pack what stands in COLLECTIONS and is not packed yet
  --files DIR    where the sources marked `pf:` are (the project's shared folder superperm/)
  --public TSV   published strings: canonical form, tab, where it is published
A packed file is never rewritten: a later round adds new entries to COLLECTIONS.
"""
from __future__ import annotations

import argparse
import collections
import gzip
import hashlib
import json
import lzma
import math
import re
import sys
import tarfile
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data" / "corpus"
LIST = CORPUS / "collections.json"
FIELDS = ("name", "length", "M", "loose_form_of", "published_as")
# n = 8 compresses well only when a string can refer to one far back
DICTIONARY = {7: 64 << 20, 8: 256 << 20, 9: 64 << 20, 10: 64 << 20, 11: 64 << 20}
SYMBOLS = "123456789AB"

C = collections.namedtuple("C", "n id how issues found relation files")
# relation as in gather.py: "new" = a search made the string; "near relative" = made by small changes to known strings
COLLECTIONS = [
    C(7, "flip_relatives", "Four loops of a mirror-pair finish swapped for four others, again and again (written out "
      "from the stored lists of loops)", [86], "2026-12-24", "near relative",
      ["loops:data/mirror_finish/islands_corpus_path.jsonl.xz", "loops:data/mirror_finish/islands_one_3cycle.jsonl.xz",
       "loops:data/mirror_finish/islands_three_3cycles.jsonl.xz"]),
    C(7, "early_long", "Strings of 5,911 letters and more from the early experiments: symmetric chains, Pantone-type "
      "tests, the annealer from random starts, the starts of two controls", [48, 49, 182], "2026-12-26", "new",
      ["data/sym_chains/symmetric_strings.jsonl", "pf:experiments/pantone7/results/fam7.jsonl",
       "pf:experiments/pantone7/results/hk7_b-2.jsonl", "pf:experiments/pantone7/results/hk7_b0.jsonl",
       "data/tsp_chain/random_starts_n7.txt", "pf:experiments/tsp_chain/out/n7_t1.best.txt",
       "data/symbol_reinsert/control.jsonl.gz", "pf:experiments/n7_restrictions_review/yes_1.txt",
       "pf:experiments/n7_restrictions_review/yes_2.txt", "pf:experiments/n7_restrictions_review/yes_3.txt"]),
    C(7, "tight_forms", "Shorter strings that the annealer's loosely spelled ones give when written tightly", [49],
      "2026-12-28", "near relative", ["tight:gathered"]),
    C(7, "price_walk_long", "Price walks' strings of 5,911 letters and more", [140, 226], "2026-12-28", "new",
      ["data/price_walk/new_strings.txt", "data/price_walk_harvest/new_strings.txt.xz"]),
    C(7, "third_hop", "Region re-solves in which a third symbol must hop", [251], "2026-12-28", "near relative",
      ["data/third_hop/new_strings.txt.xz"]),
    C(7, "band_from_edge", "Price walks into the band of M 420 to 600 from strings at its edge", [257], "2026-12-28",
      "new", ["data/band/new_strings.txt.xz"]),
    C(7, "menu_of_ends", "The record's main path with its ends laid one and two letters longer", [267], "2026-12-29",
      "new", ["data/menu/new_strings.txt.xz"]),
    C(7, "glued_paths", "First part of one main path joined to the last part of another", [273], "2026-12-29", "new",
      ["data/glue/new_strings.txt.xz"]),
    C(7, "pantone_menu", "Ends of the Pantone side's main paths laid anew", [274], "2026-12-29", "new",
      ["data/pantone_menu/new_strings.txt.xz"]),
    C(7, "gap_walk", "Walk of main paths from the record's side into the gap in M (200 to 299)", [277], "2026-12-29",
      "new", ["data/gap_walk/new_strings.txt.xz"]),
    C(7, "segments", "Whole segments of the record's main path added, dropped or swapped", [281], "2026-12-29", "new",
      ["data/segments/new_strings.txt.xz"]),
    C(7, "gap_from_above", "Price walks' strings of 5,908 and 5,909 laid anew shorter, inside the gap in M", [283],
      "2026-12-29", "new", ["data/gap_up/new_strings.txt.xz"]),
    C(7, "ridge", "Price walks' strings of 5,910 and 5,911 laid anew one letter shorter", [289], "2026-12-29", "new",
      ["data/ridge/new_strings.txt.xz"]),
    C(7, "other_spelling", "Ends laid anew from the reading of the reversed string", [292], "2026-12-30", "new",
      ["data/other_spelling/new_strings.txt.xz"]),
    C(7, "right_of_gap", "Stored strings with M 300 to 399 laid one letter shorter", [299], "2026-12-30", "new",
      ["data/right_of_gap/new_strings.txt.xz"]),
    C(7, "band_walk_up", "Walk up into the band of M 420 to 600 from the record's side", [303], "2026-12-30", "new",
      ["data/band_walk/new_strings.txt.xz"]),
    C(7, "walk_down", "Walk down into the band of M 420 to 600 from the Pantone side", [308], "2026-12-30", "new",
      ["data/walk_down/new_strings.txt.xz"]),
    C(7, "record_glue", "Main paths of the record's side glued with each other", [305], "2026-12-30", "new",
      ["data/record_glue/new_strings.txt.xz", "data/record_glue/part2_new_strings.txt.xz"]),
    C(7, "pantone_glue", "Main paths of the Pantone side glued with each other", [309], "2026-12-30", "new",
      ["data/pantone_glue/new_strings.txt.xz"]),
    C(7, "record_climb", "Glued main paths of the record's side at 5,907, climbing in M", [320], "2026-12-30", "new",
      ["pf:new_strings_2026-12-30/record_climb_5907_issue320.txt"]),
    C(7, "plateau_walk", "Walks at equal length at the top of the Pantone side", [324], "2026-12-30", "near relative",
      ["data/plateau_walk/new_strings.txt.xz"]),
    C(7, "sideways_5905", "Price walks with sideways steps across the 98 older strings of 5,905", [327], "2026-12-30",
      "near relative", ["data/sideways_5905/new_strings.txt.xz"]),
    C(7, "low_m_loops", "One loop more or fewer at 5,906 from the strings with low M", [328], "2026-12-31",
      "near relative", ["data/low_m_loops/new_strings.txt.xz"]),
    C(7, "every_m", "Sweeps for a string at every M where none was stored", [330], "2026-12-31", "new",
      ["data/every_m/new_strings.txt.xz"]),
    C(7, "band_pieces", "Main paths built inside the band of M 455 to 600 by MAP-Elites, then pieces swapped at their "
      "four-letter joins", [333, 334], "2026-12-31", "new", ["data/band_pieces/new_strings.txt.xz"]),
    C(7, "edges_of_m", "Sweeps and splices at the edges of the stretches of M with equal shortest length", [335],
      "2026-12-31", "new", ["pf:new_strings_2026-12-31/edges_issue335.txt"]),
    C(7, "hump_splices", "Main paths with M 195 to 300 spliced at equal joins", [339], "2026-12-31", "new",
      ["pf:new_strings_2026-12-31/hump_issue339.txt"]),
    C(7, "two_halves", "Two halves of known main paths of 5,906 joined by the five-letter join [54321]", [340],
      "2026-12-31", "new", ["pf:new_strings_2026-12-31/halves_issue340.txt.xz"]),
    C(7, "deep_exchange", "Exchange walk on whole strings: up to six steps out, cheaper ones in", [341], "2026-12-31",
      "near relative", ["pf:new_strings_2026-12-31/exchange_issue341.txt.xz"]),
    C(7, "launay_family", "The family of Julien Launay's W-0500 (Superpermutation Almanac, CC BY 4.0): every finish of "
      "its 250 main paths, both walks of each whole 3-cycle, and exchange walks", [344], "2026-12-31", "near relative",
      ["pf:new_strings_2026-12-31/launay_family_5905.txt.xz"]),
    C(8, "symbol_reinsert_starts", "Strings of eight symbols on which the reinsertion of a symbol was tried", [182],
      "2026-12-26", "near relative", ["data/symbol_reinsert/n8_46173.txt.gz", "data/symbol_reinsert/n8_46174.txt.gz"]),
    C(8, "deep_exchange", "Exchange walk on whole strings, from the pieces of the published record joined again", [343],
      "2026-12-31", "near relative", ["pf:new_strings_2026-12-31/n8_46173_issue343.txt.xz"]),
    C(8, "path_evolution", "Evolution of main paths in which whole islands of 42 1-cycles come loose and are tied "
      "again, then an exact finish", [348], "2026-12-31", "new",
      ["pf:new_strings_2026-12-31/n8_46173_evolution.txt.xz"]),
    C(10, "map_elites_plans", "MAP-Elites on plans of walks from a starting plan with the record's symmetry. Tied the "
      "record until W-0512 of 31 December 2026; published by Richard as W-0505 on the Superpermutation Almanac", [342, 345], "2026-12-31", "new",
      ["pf:experiments/n10_map_elites/n10_4034842_tie.txt"]),
    C(7, "tight_forms_packed", "Shorter strings that loosely spelled ones of the packed files give when written tightly",
      [330], "2026-12-31", "near relative", ["tight:packed"]),
    C(9, "plan_sampler", "Annealing over plans of Pantone's construction with the joining inside. Ties the record. "
      "The two plans are those of the published strings of this length (W-0270 and others on the Superpermutation "
      "Almanac, CC BY 4.0), the joinings are ours", [355], "2026-12-31", "near relative",
      ["pf:new_strings_2027-01-01/n9_408689_issue355.txt.xz"]),
    C(10, "two_long_exchanges", "Two long exchanges and many free ones on a regular plan of Pantone's construction, "
      "then an exact search for the joining, with the hook learned from Andrei Teodorescu's W-0512 (Superpermutation "
      "Almanac, CC BY 4.0). Tied the record until W-0537 of 2 January 2027. 12 of the plans differ from that of "
      "W-0512 in 40 to 60 of 5,040 rows, 8 stand on the other regular plan, the one under W-0505", [357],
      "2027-01-01", "new",
      ["pf:new_strings_2027-01-01/n10_4034841_issue357.txt.xz"]),
    C(10, "known_plans_with_a_hook", "The plans of three published strings (W-0512 by Andrei Teodorescu, W-0483 by "
      "Bruno Bucciotti, CC BY 4.0, and our W-0505) joined anew, with a hook. Tied the record until W-0537"
      " of 2 January 2027", [357], "2027-01-01", "near relative",
      ["pf:new_strings_2027-01-01/n10_4034841_known_plans_issue357.txt.xz"]),
    C(11, "one_long_chain", "One long closed chain of links through eleven large groups of walks of a regular plan of "
      "Pantone's construction, small exchanges after it and hundreds of free ones, then an exact search for the "
      "joining. Ties the record. The regular plan is the one under Andrei Teodorescu's W-0394 (Superpermutation "
      "Almanac, CC BY 4.0), the record W-0439 is built in the same way. Each of these plans differs from that of "
      "W-0394 in more than 2,000 of 40,320 rows", [357], "2027-01-01", "new",
      ["pf:new_strings_2027-01-01/n11_43929494_corpus_issue357.tar"]),
    C(7, "plan_archive", "MAP-Elites over plans of Pantone's construction: every plan is measured by a strict lower "
      "limit for its joining, and the best are joined by an exact search", [355], "2027-01-02", "new",
      ["pf:new_strings_2027-01-02/n7_5905_plan_archive_issue355.txt.xz"]),
    C(8, "plan_archive", "MAP-Elites over plans of Pantone's construction: every plan is measured by a strict lower "
      "limit for its joining, and the best are joined by an exact search. Ties the record", [355], "2027-01-02", "new",
      ["pf:new_strings_2027-01-02/n8_46173_plan_archive_issue355.txt.xz"]),
    C(8, "plan_sampler", "Annealing over plans of Pantone's construction with the joining inside. Ties the record",
      [355], "2026-12-31", "new", ["pf:new_strings_2027-01-02/n8_46173_plan_sampler_issue355.txt.xz"]),
    C(10, "annealed_plans_with_a_hook", "Annealing over plans with the joining inside, from plans that tied the record, "
      "then an exact search for the joining, with the hook learned from Andrei Teodorescu's W-0512 (Superpermutation "
      "Almanac, CC BY 4.0). Tied the record until W-0537 of 2 January 2027", [357], "2027-01-02", "new",
      ["pf:new_strings_2027-01-02/n10_4034841_annealed_plans_issue357.tar"]),
    C(10, "every_pair_of_knots", "From a complete search: two regular plans, one of them the one under Andrei "
      "Teodorescu's W-0512 (Superpermutation Almanac, CC BY 4.0), every pair of knots that tie 17 long walks each, all "
      "small knots for the rest. Nothing shorter comes out, and four kinds of plans give this length, 20 strings of each "
      "kind. Tied the record until W-0537 of 2 January 2027", [388], "2027-01-02", "new",
      ["pf:new_strings_2027-01-02/n10_4034841_pairs_of_knots_issue388.tar"]),
    C(10, "orders_left_alone", "THE RECORD since 2 January 2027. The regular plan under Andrei Teodorescu's W-0512 "
      "(Superpermutation Almanac, CC BY 4.0), its walks tied into a single one by two large knots and a third one that "
      "leaves eight circular orders of eight letters unvisited. 13 joining letters collect these. 111 different plans, "
      "found by annealing over sets of knots. Richard published the first as W-0537 on the Superpermutation Almanac", [388], "2027-01-02", "new",
      ["pf:new_strings_2027-01-02/n10_4034836_orders_left_alone_issue388.tar"]),
]


def name(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def canonical(s: str, n: int) -> str:
    """As `superperm.corpus.canonical`, for any n up to 11: A stands for the tenth symbol, B for the eleventh."""
    best = []
    for t in (s, s[::-1]):
        order = "".join(dict.fromkeys(t[:n * n] if len(set(t[:n * n])) == n else t))
        best.append(t.translate(str.maketrans(order, SYMBOLS[:n])))
    return min(best)


def undetour(data: bytes, at: int = 0) -> tuple[str, int]:
    """(string, where the next one starts): the Detour format of the Superpermutation Almanac, version 1, not packed.

    The string is a walk from permutation to permutation.  By rule the next step is the shortest one whose turn it is:
    n - 1 steps of one letter, then one of two letters, and so on.  The data say how many steps follow the rule and
    which other step comes then, again and again.  The SHA-256 of the string stands at the end."""
    assert data[at:at + 7] == b"Detour\x01"
    n = data[at + 7]
    alphabet = data[at + 8:at + 8 + n]
    at += 8 + n

    def number():
        nonlocal at
        value = shift = 0
        while True:
            b = data[at]
            at += 1
            value |= (b & 127) << shift
            shift += 7
            if b < 128:
                return value

    out, w, made = bytearray(), b"", [0] * (n + 1)          # w: the last n letters, made: steps of each length so far
    while True:
        todo, code = number(), number()
        while todo:
            if not made[1] and todo >= n - 1:               # n - 1 steps of one letter at once
                out += w[:n - 1]
                w = w[n - 1:] + w[:n - 1]
                made[1] = n - 1
                todo -= n - 1
                continue
            k = 1
            while made[k] >= n - k:
                k += 1
            back = w[:k][::-1]                              # a step of k letters: the first k come back in reverse
            w = w[k:] + back
            out += back
            made[k] += 1
            made[1:k] = [0] * (k - 1)
            todo -= 1
        if code == 0:
            break
        if code == 1:                                       # a whole permutation
            w = data[at:at + n]
            at += n
            out += w
        elif code == 2:                                     # letters that end in no permutation
            k = number()
            out += data[at:at + k]
            at += k
            w = b""
        else:                                               # the first k letters come back in the order of this number
            order, k = code - 3, 1
            while order >= math.factorial(k):
                order -= math.factorial(k)
                k += 1
            left, back = list(w[:k][::-1]), []
            for j in range(k - 1, -1, -1):
                back.append(left.pop(order // math.factorial(j)))
                order %= math.factorial(j)
            w = w[k:] + bytes(back)
            out += bytes(back)
        made = [0] * (n + 1)
    assert hashlib.sha256(out).digest() == data[at:at + 32]
    return out.translate(bytes.maketrans(alphabet, SYMBOLS[:n].encode())).decode(), at + 32


def windows(s: str, n: int) -> tuple[np.ndarray, np.ndarray]:
    """(code, is it a permutation) of every window of n letters."""
    a = np.frombuffer(s.encode(), np.uint8) - 49
    a[a == ord("A") - 49] = 9
    a[a == ord("B") - 49] = 10
    bit = np.zeros(256, np.uint16)                          # none for a letter that is no symbol
    bit[:n] = 1 << np.arange(n)
    bit = bit[a]
    m = len(a) - n + 1
    code, bits = np.zeros(m, np.int64), np.zeros(m, np.uint16)
    for k in range(n):
        code *= n
        code += a[k:k + m]
        bits |= bit[k:k + m]
    return code, bits == (1 << n) - 1


def is_whole(s: str, n: int) -> bool:
    code, ok = windows(s, n)
    code = np.sort(code[ok])                                # much faster than np.unique at eleven symbols
    return np.count_nonzero(code[1:] != code[:-1]) + 1 == math.factorial(n)


def is_loose(s: str, n: int) -> bool:
    """Is the string longer than the order of its permutations needs (first visits, read from either end)?"""
    for t in (s, s[::-1]):
        code, ok = windows(t, n)
        at = np.flatnonzero(ok)
        at = np.sort(at[np.unique(code[at], return_index=True)[1]])
        a = np.frombuffer(t.encode(), np.uint8)
        rows = np.lib.stride_tricks.sliding_window_view(a, n)[at]
        step = np.full(len(at) - 1, n)
        for k in range(n - 1, 0, -1):
            step[(rows[:-1, k:] == rows[1:, :n - k]).all(axis=1)] = k
        if n + step.sum() < len(t):
            return True
    return False


def m_of(s: str) -> int:
    """The 1-cycles on the main path at seven symbols: 720 - 5 x loops (whole two-letter circles)."""
    from gather import loops_of
    return 720 - 5 * len(loops_of(s))


def facts(job):
    """(string, length, M, loose_form_of) of a checked string, or an error text."""
    s, n, m = job
    if len(set(s)) != n or not is_whole(s, n):
        return f"not a superpermutation: {name(s)} ({len(s)})"
    s = canonical(s, n)
    short = None
    if n < 10 and is_loose(s, n):
        if n != 7:
            return f"loose string of {n} symbols: {name(s)}"
        from gather import shorter_spelling
        short = name(shorter_spelling(s))
    return s, len(s), m_of(s) if n == 7 else m, short


def opened(path: Path):
    how = {".gz": gzip.open, ".xz": lzma.open, ".lzma": lzma.open}.get(path.suffix, open)
    return how(path, "rt")


def built(job):
    from superperm.routes import build_string
    route, finishes = job
    return [build_string(route, f, 7, 0) for f in finishes]


def source(where: str, n: int, files: Path):
    """(string, M or None) for every string of n symbols in a source; M only where its lines give it (n = 8).
    A .tar holds Detour files (ten and eleven symbols), and their unpacked data take the place of M."""
    if where == "tight:gathered":
        from gather import read_index, shorter_spelling
        index = read_index()
        have = {e["sha"] for e in index} | ninety_eight()
        for e in index:
            if e.get("loose_form_of") and e["loose_form_of"] not in have:
                yield shorter_spelling(e["string"]), None
        return
    if where == "tight:packed":
        from gather import shorter_spelling
        listed = [c for c in catalogue() if c["n"] == n]
        have = set(stored_before()) | {r["name"] for c in listed for r in rows(c)}
        for c in listed:
            for (_, s), r in zip(strings(n, [c["technique"]]), rows(c)):
                if r["loose_form_of"] and r["loose_form_of"] not in have:
                    yield shorter_spelling(s), None
        return
    if where.startswith("loops:"):
        jobs = []
        with opened(ROOT / where[6:]) as fh:
            for r in map(json.loads, fh):
                jobs += [(r["route"], r["finishes"][i:i + 200]) for i in range(0, len(r["finishes"]), 200)]
        with Pool(4) as builders:                                   # not the pool that this generator feeds
            for ws in builders.imap(built, jobs):
                yield from ((w, None) for w in ws)
        return
    path = files / where[3:] if where.startswith("pf:") else ROOT / where
    if path.suffix == ".tar":
        with tarfile.open(path) as tar:
            for member in sorted((m for m in tar if m.name.endswith(".detour")), key=lambda m: m.name):
                data = lzma.decompress(tar.extractfile(member).read())
                s, end = undetour(data)
                assert end == len(data) and canonical(s, n) == s, member.name
                yield s, data
        return
    word = re.compile("(?<![0-9])[0-9]{%d,}(?![0-9])" % {7: 5900, 8: 46000, 9: 408_000, 10: 4_030_000}[n])
    with opened(path) as fh:
        for line in fh:
            for w in word.findall(line):
                if n < 10 and "0" in w:                             # symbols from 0
                    w = w.translate(str.maketrans("0123456789"[:n], SYMBOLS[:n]))
                elif n == 10:
                    w = w.replace("0", "A")
                m = re.match(r"(\d{1,4}) ", line)
                yield w, int(m[1]) if m and n == 8 else None


def ninety_eight() -> set[str]:
    return {x.split()[0] for x in open(ROOT / "data/cross_finish/strings_5905_reached.txt") if x.strip()}


def catalogue() -> list[dict]:
    return json.loads(LIST.read_text())["collections"] if LIST.exists() else []


def strings(n: int, techniques=None):
    """(technique, string) for every packed string of n symbols."""
    for c in catalogue():
        if c["n"] == n and (techniques is None or c["technique"] in techniques):
            with lzma.open(CORPUS / c["strings"]) as fh:
                if c["strings"].endswith(".txt.lzma"):
                    for line in fh:
                        yield c["technique"], line.decode().rstrip("\n")
                    continue
                data, at = fh.read(), 0
            while at < len(data):
                s, at = undetour(data, at)
                yield c["technique"], s


def of_length(length: int):
    """Every string of this many letters in the whole corpus, in canonical form: the first part, then the packed one."""
    from gather import read_index
    yield from (e["string"] for e in read_index() if e["length"] == length)
    for c in catalogue():
        if str(length) in c["by_length"]:
            yield from (s for _, s in strings(c["n"], [c["technique"]]) if len(s) == length)


def rows(c: dict):
    """The lines of a collection's list as dictionaries."""
    with lzma.open(CORPUS / c["list"], "rt") as fh:
        head = next(fh).split()
        for line in fh:
            yield {k: None if v == "-" else v for k, v in zip(head, line.rstrip("\n").split("\t"))}


def stored_before() -> dict:
    """name -> where it stands, for the strings of seven symbols outside the packed part."""
    from gather import read_index
    out = {e["sha"]: e["technique"] for e in read_index()}
    for f in sorted((ROOT / "data" / "known").rglob("*.txt")):
        for line in open(f):
            for w in re.findall("(?<![0-9])[1-7]{5900,}(?![0-9])", line):
                out.setdefault(name(canonical(w, 7)), "data/known")
    return out | dict.fromkeys(ninety_eight() - out.keys(), "one of the 98 older strings of 5,905")


def packer(path: Path, n: int, mode: str = "wt"):
    path.parent.mkdir(exist_ok=True)
    f = [{"id": lzma.FILTER_LZMA1, "preset": 9 | lzma.PRESET_EXTREME, "dict_size": DICTIONARY[n]}]
    return lzma.open(path, mode, format=lzma.FORMAT_ALONE, filters=f)


def build(files: Path, public: dict) -> None:
    done = catalogue()
    old = {(c["n"], c["technique"]) for c in done}
    have = {7: stored_before()}
    for c in done:
        have.setdefault(c["n"], {}).update((r["name"], c["technique"]) for r in rows(c))
    with Pool(4) as pool:
        for c in COLLECTIONS:
            if (c.n, c.id) in old:
                continue
            mine, at = have.setdefault(c.n, {}), {}
            steps = c.files[0].endswith(".tar")                     # stored as steps, not as letters
            text, table = f"n{c.n}/{c.id}." + ("detour.lzma" if steps else "txt.lzma"), []
            listing = f"n{c.n}/{c.id}.tsv.lzma"
            digest, tally, again = hashlib.sha256(), collections.Counter(), {}
            with packer(CORPUS / text, c.n, "wb" if steps else "wt") as out:
                for where in c.files:
                    jobs = ((w, c.n, m) for w, m in source(where, c.n, files))
                    size = 1 if c.n == 10 else 16
                    for got in pool.imap(facts, jobs, chunksize=size) if c.n < 11 else map(facts, jobs):
                        if isinstance(got, str):
                            raise SystemExit(f"{where}: {got}")
                        s, length, m, short = got
                        k = name(s)
                        if k in at:
                            continue
                        if k in mine:
                            again[k] = mine[k]
                            continue
                        at[k] = True
                        out.write(m if steps else s + "\n")
                        digest.update(s.encode() + b"\n")
                        tally[length] += 1
                        table.append((k, length, None if steps else m, short, public.get(s)))
            mine.update(dict.fromkeys(at, c.id))
            with packer(CORPUS / listing, 7) as out:
                out.write("\t".join(FIELDS) + "\n")
                out.writelines("\t".join("-" if x is None else str(x) for x in r) + "\n" for r in table)
            done.append({
                "n": c.n, "technique": c.id, "how": c.how, "issues": c.issues, "found": c.found, "relation": c.relation,
                "strings": text, "list": listing, "count": len(table),
                "by_length": {str(k): v for k, v in sorted(tally.items())}, "sha256_unpacked": digest.hexdigest(),
                "loose": sum(r[3] is not None for r in table), "published": sum(r[4] is not None for r in table),
                "stored_before": dict(collections.Counter(again.values()).most_common()), "sources": [w.replace("pf:", "project files: ")
                                                                        for w in c.files]})
            LIST.write_text(json.dumps({"collections": done}, indent=1, ensure_ascii=False) + "\n")
            print(c.n, c.id, len(table), dict(tally), "stored before:", len(again), flush=True)


def check(only=None) -> None:
    """Every string again: whole, canonical, named as the list says, no string twice, files as listed."""
    seen = {7: set(stored_before())}
    with Pool(4) as pool:
        for c in catalogue():
            if only and c["n"] != only:
                continue
            mine, digest, k = seen.setdefault(c["n"], set()), hashlib.sha256(), 0
            table = rows(c)
            it = ((s, c["n"], None) for _, s in strings(c["n"], [c["technique"]]))
            for got in pool.imap(facts, it, chunksize=1 if c["n"] == 10 else 16) if c["n"] < 11 else map(facts, it):
                assert not isinstance(got, str), got
                s, length, m, short = got
                r = next(table)
                assert r["name"] == name(s) and int(r["length"]) == length and r["loose_form_of"] == short, r
                assert c["n"] != 7 or int(r["M"]) == m, r
                assert r["name"] not in mine, r
                mine.add(r["name"])
                digest.update(s.encode() + b"\n")                    # canonical again: so the stored one was
                k += 1
            assert next(table, None) is None and k == c["count"]
            assert digest.hexdigest() == c["sha256_unpacked"], c["technique"]
            print(c["n"], c["technique"], k, "good", flush=True)


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("list", "show", "length", "check", "build"))
    ap.add_argument("args", nargs="*")
    ap.add_argument("--files", type=Path)
    ap.add_argument("--public", type=Path)
    a = ap.parse_args()
    if a.what == "list":
        for c in catalogue():
            print(c["n"], c["technique"], c["count"], c["by_length"] if len(c["by_length"]) < 9 else "", c["how"], sep="\t")
    elif a.what == "show":
        for _, w in strings(int(a.args[0]), a.args[1:]):
            print(w)
    elif a.what == "length":
        for w in of_length(int(a.args[0])):
            print(w)
    elif a.what == "check":
        check(int(a.args[0]) if a.args else None)
    else:
        known = dict(x.rstrip("\n").split("\t") for x in open(a.public)) if a.public else {}
        build(a.files, known)
