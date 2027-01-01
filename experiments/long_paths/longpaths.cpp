// Lister of main paths with tests on every partial main path (issue #254).
//
//   longpaths TABLE INV MMAX VMIN OUT [PART NPARTS [SPLIT]]
//
// TABLE and INV come from tables.py (the make: joins and rows, the value bounds, the renamings).  Lists every main
// path of at most MMAX rows and value VMIN or more (a multiple of 5) that passes the first test, in ONE reading
// direction, to OUT (text, rows, value) and counts to OUT.json.  Same search tree as experiments/every_path/
// allpaths.py, cut by three more tests, each of them a proof that nothing below the partial main path can pass:
//
//   reach      a 1-cycle off the path whose 2-cycles all hold two 1-cycles of the path must still be walked; the
//              best value of a continuation of m rows that walks it comes from a table (all continuations within
//              SLACK of the best value, listed once).
//   window     the best value of a continuation of m rows that keeps clear of the last W rows (exact, by a small
//              search, kept in a memo); sharper than the bound that knows only m.
//   direction  of a main path and its mirror image only the one whose first half has at least the value of its
//              last half is listed (both when equal).
//
// Stranded 1-cycles are looked for only among the 1-cycles that a short row leaves over in its own 2-cycle; each of
// them relies on one 2-cycle that still holds at most one 1-cycle of the path and is looked at again when that
// 2-cycle gets its second one.  The first test on a finished main path is done in full.
//
// Environment: TESTS (bit 1 reach, 2 window, 4 direction; default 7; 0 is the tree of allpaths.py), SLACK (2),
// W (6), WSLACK (window test only when the plain bound leaves at most this much room; default 99), REACH (file
// that keeps the reach table; the window bounds are shared between parts in REACH.window, or in the file WINDOW),
// STATS.
// For experiments with the price bound (weights.py, docs/price_bound.md), all off by default: PRE (only what begins
// with this text; the direction test still lists one of the two mirror images only), PRICE (whole-number weights that
// hold below the first rows of PRE), PLIM (cost limit, 140 = 5,904 letters), DUMP with DUMPD and DUMPMOD (write every
// DUMPMOD-th partial main path of DUMPD rows; with DUMPONLY do not go below them).  Such a run is not a full list: its
// receipt is OUT.trial.json, never OUT.json, so that run_parts and collect.py cannot take it for a finished part,
// and it refuses to write over the OUT of an ordinary run.
// Needs TABLE.names (the joins' names) beside TABLE. Legacy or incompatible cache files are rebuilt.
#include <cerrno>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <string>
#include <vector>
using namespace std;
typedef int32_t i32;

static i32 NP, NC, NQ, NN, NJ, NR, TM;
static vector<i32> cyc, w1i, w2, thr, mem, jt, cost, ji, rows, gain;
static vector<int16_t> rowc, endx, inv;          // rowc[e*6+q]: q-th 1-cycle of the row that starts at e; endx: state after it
static vector<int8_t> best;                      // best[m*NC+c]: bound on the value of <= m rows that walk c (c relative to state 0)
static int mmax, vmin, tests = 7, S = 2, W = 6, WS = 99, part = 0, nparts = 1, split_at = 8;

static uint8_t seen[1024], hits[2048];
static int16_t thr16[1024 * 7], mem16[2048 * 6], witness[1024];
static int16_t cand[1024]; static int ncand = 0; static uint8_t iscand[1024];        // 1-cycles left over in the 2-cycle of a short row
static int16_t strAt[160][64]; static int nstrAt[160];    // stranded ones among them, for each depth
static int jsel[160], dsel[160], pv[160], jc[160];
static int16_t laidAt[160][6]; static int nlAt[160];
static long long nodes = 0, listed = 0, passed = 0, splitc = 0, nested = 0, cut_reach = 0, cut_win = 0, cut_dir = 0, lookups = 0;
static long long hist_l[160][2], hist_p[160][2];
static FILE *outf = nullptr;
// the price bound: zat[d] / PD is a lower bound on the cost of any finished string below the first d + 1 rows
static const long long PD = 1000000000LL, PMAX = 10000 * PD;    // no weight above PMAX: sums stay far inside 64 bits
static int prej[160], pred[160], npre = 0, pstart = 0, rowq[8192];
static bool priced = false;
static long long lam[1024], mu[2048], endv[8192], kap = 0, zat[160], plim = 140 * PD;     // mu: for half the room
static FILE *dumpf = nullptr;
static int dumpd = -1; static bool dumponly = false;
static long long dumpn = 0, dumpmod = 1, cut_price = 0;
static vector<string> jname;

static int16_t whead[2048], wnext[1024], wprev[1024];     // for each 2-cycle the left-over 1-cycles that rely on it
static int16_t trigq[256]; static int ntrig = 0;
static uint8_t clsw[1024];                                // for each 1-cycle: how many relied-on 2-cycles it lies in (with multiplicity)
static inline void wlink(int c, int q) {
    witness[c] = q; wprev[c] = -1; wnext[c] = whead[q];
    if (whead[q] >= 0) wprev[whead[q]] = c;
    whead[q] = c;
    const int16_t *m = &mem16[q * 6];
    for (int k = 0; k < 6; k++) clsw[m[k]]++;
}
static inline void wunlink(int c) {
    int q = witness[c];
    if (wprev[c] >= 0) wnext[wprev[c]] = wnext[c]; else whead[q] = wnext[c];
    if (wnext[c] >= 0) wprev[wnext[c]] = wprev[c];
    const int16_t *m = &mem16[q * 6];
    for (int k = 0; k < 6; k++) clsw[m[k]]--;
}
// lays a 1-cycle; notes the 2-cycles through it that a left-over 1-cycle relies on.  No counts are kept: how many
// 1-cycles of the path a 2-cycle holds is counted from `seen` when it is asked for, which is seldom.
static inline void add(int c) {
    seen[c] = 1;
    if (!clsw[c]) return;
    const int16_t *t = &thr16[c * 7];
    for (int i = 0; i < 7; i++) { int q = t[i]; trigq[ntrig] = q; ntrig += whead[q] >= 0; }
}
static inline int held(int q) {
    const int16_t *m = &mem16[q * 6];
    return seen[m[0]] + seen[m[1]] + seen[m[2]] + seen[m[3]] + seen[m[4]] + seen[m[5]];
}
static inline int find_witness(int c) {                   // a 2-cycle through c with at most one 1-cycle of the path
    const int16_t *t = &thr16[c * 7];
    int w = -1;
    for (int i = 0; i < 7; i++) { int hh = held(t[i]); if (hh == 0) return t[i]; if (hh == 1) w = t[i]; }
    return w;
}
static bool first_test() {                                // the whole first test
    for (int q = 0; q < NQ; q++) hits[q] = (uint8_t)held(q);
    for (int c = 0; c < NC; c++) {
        if (seen[c]) continue;
        const int16_t *t = &thr16[c * 7];
        bool alive = false;
        for (int i = 0; i < 7; i++) if (hits[t[i]] <= 1) { alive = true; break; }
        if (!alive) return false;
    }
    return true;
}

// ---- small searches on continuations (no hits kept: only "no 1-cycle twice") -------------------------------------
static uint8_t seen2[1024];
static int cthr, cm;
static int8_t *bcur;
// max value >= cthr below, or -99; marks bcur for the reach table when it is set
static int crec(int depth, int x, int v, bool first_only) {
    int res = -99, left = cm - depth - 1;
    for (int a = 0; a < NJ; a++) {
        int j = ji[a];
        for (int b = 0; b < NR; b++) {
            int d = rows[b], vv = v + d - 5 - cost[j];
            if (vv + gain[left] < cthr) continue;
            int e = jt[(size_t)j * NP + x];
            const int16_t *rc = &rowc[(size_t)e * 6];
            int q = 0;
            for (; q < d; q++) { if (seen2[rc[q]]) break; seen2[rc[q]] = 1; }
            if (q == d) {
                nested++;
                int sub = vv >= cthr ? vv : -99;
                if (!(first_only && sub > -99) && left) { int r = crec(depth + 1, endx[(size_t)e * 6 + d - 1], vv, first_only); if (r > sub) sub = r; }
                if (bcur && sub > -99) for (int i = 0; i < d; i++) if (bcur[rc[i]] < sub) bcur[rc[i]] = sub;
                if (sub > res) res = sub;
            }
            for (int i = q - 1; i >= 0; i--) seen2[rc[i]] = 0;
            if (first_only && res > -99) return res;
        }
    }
    return res;
}
static void build_reach(int M) {
    best.assign((size_t)(M + 1) * NC, -99);
    for (cm = 1; cm <= M; cm++) {
        cthr = gain[cm] - S; bcur = &best[(size_t)cm * NC];
        for (int c = 0; c < NC; c++) bcur[c] = cthr - 1;
        crec(0, 0, 0, false);
    }
    bcur = nullptr;
    fprintf(stderr, "reach table to %d rows, slack %d: %lld steps\n", M, S, nested);
}
// window test: lo/hi bounds on the best value of `left` rows that keep clear of the last W rows, by (last rows, left)
static vector<int8_t> wlo, whi;
static long long wbase = 7, wmod = 1, wentries = 0;
static uint32_t wcode[160]; static int rstar[160];                               // code of the last W rows at each depth (0 = no row there)
static bool window_ok(int depth, int x, int left, int need) {
    size_t key = (size_t)wcode[depth] * (mmax + 1) + left;
    int lo = wlo[key], hi = whi[key];
    if (need <= lo) return true;
    if (need >= hi) return false;
    if (lo == -60 && hi == 60) wentries++;
    int first = depth - W + 1;
    if (first < 0) first = 0;
    for (int i = first; i <= depth; i++) for (int k = 0; k < nlAt[i]; k++) seen2[laidAt[i][k]] = 1;
    cthr = need; cm = left;
    bool r = crec(0, x, 0, true) > -99;
    for (int i = first; i <= depth; i++) for (int k = 0; k < nlAt[i]; k++) seen2[laidAt[i][k]] = 0;
    if (r) wlo[key] = need; else whi[key] = need;
    return r;
}

// The window bounds are facts about the make alone, so parts of one run share them through a file: read at the
// start, merged (larger lo, smaller hi) and written back at the end.  A lost update only costs a search again.
// puts a finished file in place; Windows does not rename onto a file that is there
static void put_in_place(const string &tmp, const string &dst) {
#ifdef _WIN32
    remove(dst.c_str());
#endif
    if (rename(tmp.c_str(), dst.c_str())) remove(tmp.c_str());
}
// Cache keys are exact input bytes, not just dimensions (issue #269).
// Bump the format whenever the meaning or derivation of a bound changes.
static const uint32_t cache_format = 0x4c504301;
static vector<uint8_t> cache_key;
static void key_append(const void *ptr, size_t n) {
    const uint8_t *p = static_cast<const uint8_t *>(ptr);
    cache_key.insert(cache_key.end(), p, p + n);
}
static bool key_matches_bytes(FILE *r, const void *ptr, size_t n) {
    const uint8_t *p = static_cast<const uint8_t *>(ptr);
    uint8_t buf[8192];
    for (size_t i = 0; i < n;) {
        size_t k = n - i < sizeof(buf) ? n - i : sizeof(buf);
        if (fread(buf, 1, k, r) != k || memcmp(buf, p + i, k)) return false;
        i += k;
    }
    return true;
}
static bool cache_matches(FILE *r, bool reach) {
    uint32_t fmt;
    uint64_t n, expected = cache_key.size() + (reach ? inv.size() * sizeof(inv[0]) : 0);
    return fread(&fmt, sizeof(fmt), 1, r) == 1 && fmt == cache_format &&
           fread(&n, sizeof(n), 1, r) == 1 && n == expected &&
           key_matches_bytes(r, cache_key.data(), cache_key.size()) &&
           (!reach || key_matches_bytes(r, inv.data(), inv.size() * sizeof(inv[0])));
}
static bool write_cache_key(FILE *w, bool reach) {
    uint64_t n = cache_key.size() + (reach ? inv.size() * sizeof(inv[0]) : 0);
    return fwrite(&cache_format, sizeof(cache_format), 1, w) == 1 &&
           fwrite(&n, sizeof(n), 1, w) == 1 &&
           fwrite(cache_key.data(), 1, cache_key.size(), w) == cache_key.size() &&
           (!reach || fwrite(inv.data(), sizeof(inv[0]), inv.size(), w) == inv.size());
}
static string wfile;
static void window_merge(bool save) {
    if (wfile.empty()) return;
    FILE *r = fopen(wfile.c_str(), "rb");
    i32 hd[4] = {0, 0, 0, 0};
    if (r && fread(hd, 4, 4, r) == 4 && hd[0] == mmax && hd[1] == W && hd[2] == (i32)wmod && hd[3] == NC &&
        cache_matches(r, false)) {
        vector<int8_t> a(wlo.size()), b(whi.size());
        if (fread(a.data(), 1, a.size(), r) == a.size() && fread(b.data(), 1, b.size(), r) == b.size() &&
            fgetc(r) == EOF && !ferror(r))
            for (size_t i = 0; i < a.size(); i++) { if (a[i] > wlo[i]) wlo[i] = a[i]; if (b[i] < whi[i]) whi[i] = b[i]; }
    }
    if (r) fclose(r);
    if (!save) return;
    string tmp = wfile + ".tmp" + to_string((long long)time(nullptr)) + "." + to_string(part);
    FILE *w = fopen(tmp.c_str(), "wb");
    if (!w) return;
    hd[0] = mmax; hd[1] = W; hd[2] = (i32)wmod; hd[3] = NC;
    bool ok = fwrite(hd, 4, 4, w) == 4 && write_cache_key(w, false) &&
              fwrite(wlo.data(), 1, wlo.size(), w) == wlo.size() &&
              fwrite(whi.data(), 1, whi.size(), w) == whi.size();
    if (fclose(w) == 0 && ok) put_in_place(tmp, wfile); else remove(tmp.c_str());
}

static void put_text(FILE *f, int depth) {
    for (int i = 0; i <= depth; i++) {
        if (i && jname[jsel[i]] != "321") fprintf(f, "[%s]", jname[jsel[i]].c_str());
        fputc('0' + dsel[i], f);
    }
}
[[noreturn]] static void refuse(const char *why) { fprintf(stderr, "%s\n", why); exit(2); }
static long long whole(const char *name, long long lo, long long hi) {
    const char *t = getenv(name);
    char *e = nullptr;
    errno = 0;
    long long v = t ? strtoll(t, &e, 10) : 0;
    if (!t || e == t || *e || errno || v < lo || v > hi) { fprintf(stderr, "%s: ", name); refuse("a whole number in range is needed"); }
    return v;
}
static void read_pre(const char *t) {
    while (*t) {
        int j = -1;
        string nm = "321";
        if (*t == '[') {
            const char *z = strchr(t, ']');
            if (!z || !npre) refuse("PRE: a join without an end, or before the first row");
            nm.assign(t + 1, z); t = z + 1;
        }
        for (int i = 0; i < NJ; i++) if (jname[ji[i]] == nm) j = ji[i];
        if (npre && j < 0) refuse("PRE: a join this table does not have");
        int d = *t - '0'; bool known = false;
        for (int i = 0; i < NR; i++) known |= rows[i] == d;
        if (!known) refuse("PRE: a row this table does not have");
        if (npre >= mmax) refuse("PRE: more rows than MMAX");
        prej[npre] = npre ? j : 0; pred[npre++] = d; t++;
    }
    if (!npre) refuse("PRE is empty");
}
static uint64_t fnv(const vector<char> &b) {
    uint64_t h = 1469598103934665603ULL;
    for (char c : b) { h ^= (unsigned char)c; h *= 1099511628211ULL; }
    return h;
}
static vector<char> file_bytes(const string &name) {
    vector<char> b; char buf[65536]; size_t k;
    FILE *g = fopen(name.c_str(), "rb");
    if (!g) refuse("a file is not readable");
    while ((k = fread(buf, 1, sizeof buf, g)) > 0) b.insert(b.end(), buf, buf + k);
    fclose(g);
    return b;
}
// written by weights.py, all 64-bit: PRICE2, PD, hash of TABLE, hash of TABLE.names, MMAX, rows of the prefix, bound
// there, kap, a join and a length for each row, lam[NC], endv[NP], mu[NQ], hash of everything before it
static void read_price(const char *name, const string &table) {
    vector<char> b = file_bytes(name);
    vector<long long> a(b.size() / 8);
    if (b.size() % 8 || a.size() < 8) refuse("PRICE: not a file of weights");
    memcpy(a.data(), b.data(), b.size());
    if (memcmp(b.data(), "PRICE2\0\0", 8) || a[1] != PD) refuse("PRICE: not a file of weights");
    if ((uint64_t)a.back() != fnv(vector<char>(b.begin(), b.end() - 8))) refuse("PRICE: the file is damaged");
    a.pop_back();
    if ((uint64_t)a[2] != fnv(file_bytes(table)) || (uint64_t)a[3] != fnv(file_bytes(table + ".names")))
        refuse("PRICE: made with another table");
    if (a[4] != mmax) refuse("PRICE: made for another MMAX");
    if (a[5] < 1 || a[5] > npre || a.size() != 8 + 2 * (size_t)a[5] + NC + NP + NQ) refuse("PRICE: made below other rows than PRE");
    pstart = (int)a[5];
    for (int i = 0; i < pstart; i++)
        if (a[8 + 2 * i] != prej[i] || a[9 + 2 * i] != pred[i]) refuse("PRICE: made below other rows than PRE");
    for (size_t i = 6; i < a.size(); i++) if (a[i] > PMAX || a[i] < -PMAX) refuse("PRICE: a weight is out of range");
    zat[pstart - 1] = a[6]; kap = a[7];
    const long long *w = &a[8 + 2 * pstart];
    copy(w, w + NC, lam); copy(w + NC, w + NC + NP, endv); copy(w + NC + NP, w + NC + NP + NQ, mu);
    for (int e = 0; e < NP; e++) {                         // the 2-cycle a row that starts at e lies in
        rowq[e] = -1;
        for (int i = 0; i < 7; i++) {
            int q = thr[rowc[(size_t)e * 6] * 7 + i], k = 0;
            for (int b = 0; b < 6; b++) for (int c = 0; c < 6; c++) k += mem[q * 6 + b] == rowc[(size_t)e * 6 + c];
            if (k == 6) rowq[e] = q;
        }
        if (rowq[e] < 0) refuse("a row in no 2-cycle");
    }
}

// ---- the main search -----------------------------------------------------------------------------------------------
static void rec(int depth, int x, int v, int p) {
    pv[depth] = v;
    int left = mmax - depth - 1, K = depth + 1;
    int njj = depth == 0 ? 1 : NJ;
    const int16_t *ps = depth ? strAt[depth - 1] : nullptr; int pn = depth ? nstrAt[depth - 1] : 0;
    for (int a = 0; a < njj; a++) {
        int j = ji[a];
        int cj = depth == 0 ? 0 : cost[j];
        int e = depth == 0 ? 0 : jt[(size_t)j * NP + x];
        const int16_t *rc = &rowc[(size_t)e * 6];
        int q = 0;                                         // 1-cycles of this block laid so far
        int16_t fresh[64]; int nf = 0;                     // left-over 1-cycles stranded by this block's rows
        for (int b = NR - 1; b >= 0; b--) {                // rows from the shortest: each is the one before plus a few
            int d = rows[b];
            int vv = v + d - 5 - cj;
            bool clear = true;
            for (int i = q; i < d; i++) if (seen[rc[i]]) { clear = false; break; }
            if (!clear) break;
            if (depth < npre && (d != pred[depth] || (depth && j != prej[depth]))) continue;
            if (vv + gain[left] < vmin) continue;          // too little value: a longer row may still do
            // the tests that need no bookkeeping come first: a row they cut is never laid
            int xx = endx[(size_t)e * 6 + d - 1];
            jsel[depth] = j; dsel[depth] = d; jc[depth] = cj; pv[K] = vv;
            if ((tests & 4) && 2 * K > mmax) {             // every final length has both halves inside the rows laid
                // rstar: the largest final length whose first half has at least the value of its last half (taking
                // the least final value).  It is fixed by the first half of the rows, so it is worked out twice
                // (the second time the join after the middle row is known) and then handed down.
                int rs;
                if (K <= mmax / 2 + 2) {
                    rs = -1;
                    for (int r = mmax; r >= K; r--) {
                        int h = r / 2, hh = r - h;
                        if (pv[h] + pv[hh] + (hh < K ? jc[hh] : 5) >= vmin) { rs = r; break; }
                    }
                } else rs = rstar[depth - 1];
                rstar[depth] = rs;
                if (rs < K || vv + gain[rs - K] < vmin) { cut_dir++; continue; }
            }
            if (priced && depth >= pstart) {
                long long z = zat[depth - 1] - endv[x] + (1 + cj / 5) * PD - kap - mu[rowq[e]] * (d > 3 ? 2 : 1) + endv[xx];
                for (int i = 0; i < d; i++) z -= lam[rc[i]];
                zat[depth] = z;
                if (z > plim) { cut_price++; continue; }
            }
            nlAt[depth] = d; for (int i = 0; i < d; i++) laidAt[depth][i] = rc[i];
            wcode[depth] = (uint32_t)(((depth ? (long long)wcode[depth - 1] : 0) * wbase + 1 + a * NR + b) % wmod);
            if ((tests & 2) && left && vv < vmin && vv + gain[left] - vmin <= WS && !window_ok(depth, xx, left, vmin - vv)) {
                cut_win++; continue;
            }
            for (; q < d; q++) add(rc[q]);
            for (int i = 0; i < ntrig; i++) {              // left-over 1-cycles that may have lost the 2-cycle they relied on
                int tq = trigq[i];
                if (held(tq) < 2) continue;
                for (int c = whead[tq], nx; c >= 0; c = nx) {
                    nx = wnext[c];
                    if (seen[c]) continue;
                    int w = find_witness(c);
                    if (w >= 0) { wunlink(c); wlink(c, w); continue; }
                    bool in = false;
                    for (int k = 0; k < pn; k++) if (ps[k] == c) { in = true; break; }
                    for (int k = 0; k < nf && !in; k++) if (fresh[k] == c) in = true;
                    if (!in && nf < 64) fresh[nf++] = c;
                }
            }
            ntrig = 0;
            bool ok = true;
            int nc0 = ncand;
            if (tests & 1) {
                // stranded 1-cycles: those of the row before that are still off the path, then new ones
                int16_t *st = strAt[depth]; int ns = 0;
                for (int i = 0; i < pn; i++) if (!seen[ps[i]]) st[ns++] = ps[i];
                for (int i = 0; i < nf; i++) if (!seen[fresh[i]] && ns < 64) st[ns++] = fresh[i];
                for (int i = d; i < 6; i++) {              // what this row leaves over in its 2-cycle
                    int c = rc[i];
                    if (seen[c] || iscand[c]) continue;
                    iscand[c] = 1;
                    cand[ncand++] = c;
                    int w = find_witness(c);
                    if (w >= 0) wlink(c, w);
                    else { witness[c] = -1; if (ns < 64) st[ns++] = c; }
                }
                nstrAt[depth] = ns;
                if (ns && left && vv + gain[left] - vmin <= S) {
                    lookups += ns;
                    const int8_t *bb = &best[(size_t)left * NC]; const int16_t *iv = &inv[(size_t)xx * NC];
                    for (int i = 0; i < ns; i++) if (vv + bb[iv[st[i]]] < vmin) { ok = false; cut_reach++; break; }
                }
            }
            if (ok && depth == split_at - 1 && splitc++ % nparts != part) ok = false;
            if (ok) {
                bool counted = depth >= split_at - 1 || part == 0;
                int pp = p + d;
                if (counted) nodes++;
                if (counted && K >= npre && vv >= vmin && (720 - pp) % 5 == 0) {
                    bool canon = true;
                    if (tests & 4) { int h = K / 2, hh = K - h; canon = h == 0 || pv[h] >= vv - pv[hh] - jc[hh]; }
                    if (canon) {
                        int w = vv > vmin ? 1 : 0;
                        listed++; hist_l[K][w]++;
                        if (((tests & 1) ? nstrAt[depth] == 0 : true) && first_test()) {
                            passed++; hist_p[K][w]++;
                            if (outf) {
                                put_text(outf, depth);
                                fprintf(outf, " %d %d\n", K, vv);
                            }
                        }
                    }
                }
                bool below = left > 0;
                if (dumpf && K == dumpd) {
                    if (dumpn++ % dumpmod == 0) { put_text(dumpf, depth); fputc('\n', dumpf); }
                    if (dumponly) below = false;
                }
                if (below) rec(depth + 1, xx, vv, pp);
            }
            while (ncand > nc0) { int c = cand[--ncand]; if (witness[c] >= 0) wunlink(c); iscand[c] = 0; }
        }
        for (int i = q - 1; i >= 0; i--) seen[rc[i]] = 0;
    }
}

int main(int argc, char **argv) {
    if (argc < 6) { fprintf(stderr, "longpaths TABLE INV MMAX VMIN OUT [PART NPARTS [SPLIT]]\n"); return 2; }
    FILE *f = fopen(argv[1], "rb");
    i32 h[7];
    if (!f || fread(h, 4, 7, f) != 7) return 1;
    NP = h[0]; NC = h[1]; NQ = h[2]; NN = h[3]; NJ = h[4]; NR = h[5]; TM = h[6];
    key_append(h, sizeof(h));
    auto rd = [&](vector<i32> &v, size_t n) {
        v.resize(n); if (fread(v.data(), 4, n, f) != n) exit(1);
        key_append(v.data(), n * sizeof(v[0]));
    };
    rd(cyc, NP); rd(w1i, NP); rd(w2, NP); rd(thr, NC * 7); rd(mem, NQ * 6); rd(jt, (size_t)NN * NP); rd(cost, NN);
    rd(ji, NJ); rd(rows, NR); rd(gain, TM + 1);
    fclose(f);
    { string nn = string(argv[1]) + ".names"; FILE *g = fopen(nn.c_str(), "r"); char buf[64];
      while (g && fscanf(g, "%63s", buf) == 1) { jname.push_back(buf); key_append(buf, strlen(buf) + 1); }
      if (g) fclose(g);
      if ((int)jname.size() != NN) { fprintf(stderr, "no join names\n"); return 1; } }
    mmax = atoi(argv[3]); vmin = atoi(argv[4]);
    if (mmax > TM || mmax > 150) { fprintf(stderr, "table reaches %d rows\n", TM); return 2; }
    if (argc > 7) { part = atoi(argv[6]); nparts = atoi(argv[7]); }
    if (argc > 8) split_at = atoi(argv[8]);
    if (getenv("TESTS")) tests = atoi(getenv("TESTS"));
    if (getenv("SLACK")) S = atoi(getenv("SLACK"));
    if (getenv("W")) W = atoi(getenv("W"));
    if (getenv("WSLACK")) WS = atoi(getenv("WSLACK"));
    rowc.resize((size_t)NP * 6); endx.resize((size_t)NP * 6);
    for (int e0 = 0; e0 < NP; e0++) {
        int e = e0;
        for (int q = 0; q < 6; q++) { rowc[(size_t)e0 * 6 + q] = cyc[e]; int x = w1i[e]; endx[(size_t)e0 * 6 + q] = x; e = w2[x]; }
    }
    clock_t t0 = clock();
    if (tests & 1) {
        inv.resize((size_t)NP * NC);
        FILE *g = fopen(argv[2], "rb");
        if (!g || fread(inv.data(), 2, inv.size(), g) != inv.size()) { fprintf(stderr, "no renamings\n"); return 1; }
        fclose(g);
        const char *rf = getenv("REACH");                   // the table depends on the make, MMAX and SLACK only
        FILE *r = rf ? fopen(rf, "rb") : nullptr;
        i32 hd[3] = {0, 0, 0};
        bool cached = false;
        if (r && fread(hd, 4, 3, r) == 3 && hd[0] == mmax && hd[1] == S && hd[2] == NC && cache_matches(r, true)) {
            best.resize((size_t)(mmax + 1) * NC);
            cached = fread(best.data(), 1, best.size(), r) == best.size() && fgetc(r) == EOF && !ferror(r);
        }
        if (r) fclose(r);
        if (!cached) {
            build_reach(mmax);
            if (rf) {
                string tmp = string(rf) + ".tmp" + to_string((long long)clock()) + "." + to_string(part);
                FILE *w = fopen(tmp.c_str(), "wb");
                if (w) {
                    hd[0] = mmax; hd[1] = S; hd[2] = NC;
                    bool ok = fwrite(hd, 4, 3, w) == 3 && write_cache_key(w, true) &&
                              fwrite(best.data(), 1, best.size(), w) == best.size();
                    if (fclose(w) == 0 && ok) put_in_place(tmp, rf); else remove(tmp.c_str());
                }
            }
        }
    }
    long long table_steps = nested; nested = 0;
    if (tests & 2) {
        wbase = (long long)NJ * NR + 1;
        while (W > 1) { wmod = 1; for (int i = 0; i < W; i++) wmod *= wbase; if (wmod * (mmax + 1) <= 40000000LL) break; W--; }
        if (W == 1) wmod = wbase;
        wlo.assign((size_t)wmod * (mmax + 1), -60); whi.assign((size_t)wmod * (mmax + 1), 60);
        if (getenv("WINDOW")) wfile = getenv("WINDOW");
        else if (getenv("REACH")) { wfile = getenv("REACH"); wfile += ".window"; }
        window_merge(false);
    }
    for (int i = 0; i < NC * 7; i++) thr16[i] = thr[i];
    for (int i = 0; i < NQ * 6; i++) mem16[i] = mem[i];
    for (int i = 0; i < 2048; i++) whead[i] = -1;
    bool trial = getenv("PRE") || getenv("PRICE") || getenv("DUMP") || getenv("DUMPONLY");
    if (getenv("PRE")) read_pre(getenv("PRE"));
    if (getenv("PLIM")) {
        char *e = nullptr; double v = strtod(getenv("PLIM"), &e);
        if (e == getenv("PLIM") || *e || !(v >= 0 && v <= 1000)) refuse("PLIM: a cost is needed");
        plim = llround(v * PD);
    }
    if (getenv("PRICE")) { read_price(getenv("PRICE"), argv[1]); priced = true; }
    if (trial && strcmp(argv[5], "-")) {                   // never over the file of an ordinary run
        auto there = [](const string &n) { FILE *g = fopen(n.c_str(), "rb"); if (g) fclose(g); return g != nullptr; };
        string o = argv[5];
        if (there(o + ".json") || (there(o) && !there(o + ".trial.json"))) refuse("OUT: a trial may not replace an ordinary run");
    }
    if (getenv("DUMP")) {
        dumpd = (int)whole("DUMPD", 1, mmax); dumponly = getenv("DUMPONLY") != nullptr;
        if (getenv("DUMPMOD")) dumpmod = whole("DUMPMOD", 1, 1LL << 60);
        if (!(dumpf = fopen(getenv("DUMP"), "w"))) refuse("DUMP: the file cannot be written");
    } else if (getenv("DUMPONLY")) refuse("DUMPONLY needs DUMP and DUMPD");
    if (strcmp(argv[5], "-")) {                            // opened only now: a refused run leaves every file as it was
        outf = fopen(argv[5], "w");
        if (trial && !outf) refuse("OUT: the file cannot be written");
    }
    rec(0, 0, 0, 0);
    if (dumpf) { bool bad = ferror(dumpf); if (fclose(dumpf) || bad) refuse("DUMP: writing failed"); }
    if (priced) printf("cut by the price bound %lld\n", cut_price);
    double s = double(clock() - t0) / CLOCKS_PER_SEC;
    if (outf) fclose(outf);
    if (tests & 2) window_merge(true);
    printf("rows<=%d value>=%d tests %d part %d/%d: %lld steps, %lld listed, %lld pass, %.1f s; window searches %lld steps, memo %zu; "
           "cuts reach %lld window %lld direction %lld\n", mmax, vmin, tests, part, nparts, nodes, listed, passed, s, nested,
           (size_t)wentries, cut_reach, cut_win, cut_dir);
    if (getenv("STATS")) printf("reach lookups %lld\n", lookups);
    if (strcmp(argv[5], "-")) {
        string jn = string(argv[5]) + ".json";
        if (trial) jn = string(argv[5]) + ".trial.json";
        FILE *o = fopen(jn.c_str(), "w");
        fprintf(o, "{\"mmax\": %d, \"vmin\": %d, \"tests\": %d, \"slack\": %d, \"window\": %d, \"part\": %d, \"nparts\": %d, \"split\": %d, "
                   "\"steps\": %lld, \"window_steps\": %lld, \"table_steps\": %lld, \"listed\": %lld, \"passed\": %lld, \"seconds\": %.1f, \"counts\": [",
                mmax, vmin, tests, S, W, part, nparts, split_at, nodes, nested, table_steps, listed, passed, s);
        bool firstc = true;
        for (int m = 0; m <= mmax; m++) for (int w = 0; w < 2; w++) if (hist_l[m][w]) {
            fprintf(o, "%s[%d, %d, %lld, %lld]", firstc ? "" : ", ", m, vmin + 5 * w, hist_l[m][w], hist_p[m][w]); firstc = false; }
        fprintf(o, "]}\n");
        fclose(o);
    }
    return 0;
}
