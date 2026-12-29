"""Record a whole search for the animated page viz/index.html.

    python make_trace.py TABLE MMAX VMIN OUT.json

Builds a copy of ../longpaths.cpp that writes every attempt of the search (which row was tried, at which depth,
and what became of it) and packs the record as OUT.json: one array, the first entry the make's blocks and value
bounds, then one entry for each attempt:

    [code, depth, join, row length, value, first 1-cycle of the block]   and for "L" the stranded 1-cycles

codes: X crossing, V value bound, D direction, W window, L laid, R the laid row is cut by the reach test,
F a complete main path of value VMIN, P it passes the first test.  Serve index.html with OUT.json beside it as
trace.json.  TABLE comes from ../tables.py.  44 rows of the record's make give 83,438 attempts.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent

PATCHES = [
    ("static vector<string> jname;", """static vector<string> jname;
static FILE *tf = nullptr;
#define T(code) do { if (tf) fprintf(tf, "%s %d %d %d %d %d\\n", code, depth, a, d, vv, (int)rc[0]); } while (0)"""),
    ("if (!clear) break;", 'if (!clear) { T("X"); break; }'),
    ("if (vv + gain[left] < vmin) continue; ", 'if (vv + gain[left] < vmin) { T("V"); continue; } '),
    ("{ cut_dir++; continue; }", '{ cut_dir++; T("D"); continue; }'),
    ("                cut_win++; continue;", '                cut_win++; T("W"); continue;'),
    ("            if (ok && depth == split_at - 1", """            if (tf) { fprintf(tf, "L %d %d %d %d %d |", depth, a, d, vv, (int)rc[0]);
                for (int i = 0; i < nstrAt[depth]; i++) fprintf(tf, " %d", strAt[depth][i]);
                fprintf(tf, "\\n"); if (!ok) T("R"); }
            if (ok && depth == split_at - 1"""),
    ("                            passed++; hist_p[K][w]++;", '                            passed++; hist_p[K][w]++; T("P");'),
    ("                        listed++; hist_l[K][w]++;", '                        listed++; hist_l[K][w]++; T("F");'),
    ("    clock_t t0 = clock();", """    if (getenv("TRACE")) { tf = fopen(getenv("TRACE"), "w");
        vector<int> seenx(NP, 0), qu{0}; seenx[0] = 1; vector<char> sb(NP, 0); bool first = true;
        for (size_t h = 0; h < qu.size(); h++) { int x = qu[h];             // every block the search can reach
            for (int a = 0; a < (first ? 1 : NJ); a++) { int e = first ? 0 : jt[(size_t)ji[a] * NP + x];
                if (!sb[e]) { sb[e] = 1; fprintf(tf, "B"); for (int i = 0; i < 6; i++) fprintf(tf, " %d", rowc[(size_t)e * 6 + i]); fprintf(tf, "\\n"); }
                for (int b = 0; b < NR; b++) { int xx = endx[(size_t)e * 6 + rows[b] - 1]; if (!seenx[xx]) { seenx[xx] = 1; qu.push_back(xx); } } }
            first = false; }
        fprintf(tf, "G"); for (int i = 0; i <= mmax; i++) fprintf(tf, " %d", gain[i]); fprintf(tf, "\\n"); }
    clock_t t0 = clock();"""),
]


def main(table, mmax, vmin, out):
    src = (HERE.parent / "longpaths.cpp").read_text()
    for a, b in PATCHES:
        assert src.count(a) == 1, a
        src = src.replace(a, b)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "trace.cpp").write_text(src)
        subprocess.run(["g++", "-O2", "-std=c++17", "-o", str(tmp / "trace"), str(tmp / "trace.cpp")], check=True)
        subprocess.run([str(tmp / "trace"), table, table + ".inv", str(mmax), str(vmin), str(tmp / "list.txt")],
                       check=True, env=dict(os.environ, TRACE=str(tmp / "trace.txt")), stdout=subprocess.DEVNULL)
        lines = (tmp / "trace.txt").read_text().splitlines()
    events, gain = [], None
    for line in lines:
        p = line.split()
        if p[0] == "B":
            continue
        if p[0] == "G":
            gain = list(map(int, p[1:]))
        elif p[0] == "L":
            events.append(["L"] + list(map(int, p[1:6])) + [list(map(int, p[7:]))])
        else:
            events.append([p[0]] + list(map(int, p[1:6])))
    blocks, seen = [], {}                      # each block once, in the order the search first reaches it
    for line in lines:
        p = line.split()
        if p[0] != "B":
            continue
        c = list(map(int, p[1:]))
        if min(c) not in seen:
            seen[min(c)] = c
            blocks.append(c)
        else:
            o = seen[min(c)]
            i = o.index(c[0])
            assert o[i:] + o[:i] == c
    cells = [c for b in blocks for c in b]
    assert len(cells) == len(set(cells))
    with open(out, "w") as f:
        f.write("[\n" + json.dumps(dict(mmax=int(mmax), vmin=int(vmin), gain=gain, blocks=blocks), separators=(",", ":")))
        for e in events:
            f.write(",\n" + json.dumps(e, separators=(",", ":")))
        f.write("\n]\n")
    print(len(events), "attempts,", len(blocks), "blocks")


if __name__ == "__main__":
    main(*sys.argv[1:5])
