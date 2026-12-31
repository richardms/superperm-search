#pragma once
#include <cstdint>
#include <vector>
#include <string>
#include <type_traits>
#include <stdexcept>

namespace s8 {
using U = uint32_t;
using Wide = unsigned long long;
constexpr int rows = 5040, roots = 697, levels = 120, colours = 720, groups = 504;
constexpr Wide signature = 10515152603008216887ULL;
constexpr int rootCount = 2854801;
constexpr int maxChoices = 30;
constexpr unsigned maskLast = 0xffffu;
struct alignas(16) State {
    U used[24];  // 720 bits, followed by 48 bits of metadata
    U once[16];  // at least one hit per support
    U twice[16]; // two or more hits per support
};
static_assert(sizeof(State) == 224 && std::is_trivially_copyable<State>::value, "state format");
struct Tables {
    U move[rows][32]; // packed colour and delta index, with two spare lanes
    U support[groups][24];
    State change[rows * 6];
};
struct Rules {
    int floor[levels], later[levels], dynF, dynS;
    uint16_t need[levels][80];
};
struct Step {
    U active, stack, cut, hits, pass, peak, fail, pad;
};
struct Result {
    Wide nodes = 0, hits = 0, pass = 0;
    U peak = 0;
    Wide byRoot[roots]{};
    Wide cuts = 0, rounds = 0;
    U high = 0;
    double gpuSeconds = 0.0;
};
struct Queue {
    Result sums;
    std::vector<State> active, stack;
};
#ifdef __CUDACC__
#define S8_FN __host__ __device__ __forceinline__
#else
#define S8_FN inline
#endif
// Since x=0, every score is 5*r-8*holes. r<=96 and floor>=-72 imply holes<=69.
// No truncation of the 1000 peak sentinel. Three root bits fit beside last.
S8_FN U meta(int r, int holes, int peak, int k) {
    return U(r) | (U(holes) << 7) | (U(peak) << 14) | (U(k >> 3) << 24);
}
S8_FN U tail(int last, int k) { return (U(last) << 16) | (U(k & 7) << 29); }
S8_FN int ordinal(U x, U y) { return int((x >> 24) * 8 + (y >> 29)); }
S8_FN int lastRow(U x) { return (x >> 16) & 8191; }
S8_FN int depth(U x) { return x & 127; }
S8_FN int holes(U x) { return (x >> 7) & 127; }
S8_FN int peak(U x) { return (x >> 14) & 1023; }
S8_FN int score(U x) { return 5 * depth(x) - 8 * holes(x); }
S8_FN int needAt(const Rules &rules, int r, int score) {
    return score >= -29 && score <= 43 ? rules.need[r][score + 29] : 0;
}
S8_FN int limitAt(const Rules &q, int r, int high) {
    int t = q.dynS - high;
    if (t > q.dynF)
        t = q.dynF;
    return t > q.floor[r] ? t : q.floor[r];
}
// Keep depth-first space for one path before approaching the spill limit.
S8_FN int takeCount(int total, int width, int cap) {
    int safe = (cap - total - 30 * levels) / 29;
    if (safe < 1)
        safe = 1;
    if (safe > width)
        safe = width;
    return total < safe ? total : safe;
}
#undef S8_FN
struct Interrupt {};
using Check = bool (*)();
struct Device {
    virtual ~Device() = default;
    virtual void solve(Queue &, Check check, bool testPause) = 0;
};
Device *openDevice(const Rules &, const Tables &, int width, int spill, int rounds, int variant);
} // namespace s8
