// How many walked 2-cycles two strings can be made to share: the same number as `shared` in
// ../structure_census/structure.py, by bit counts, for thousands of strings.
//
// usage: pairs MAPS SETS OUT THREADS
//   MAPS  10,080 x 840 int32, the map on 2-cycles of every renaming and direction (structure.maps)
//   SETS  N x 840 bytes, 0 or 1
//   OUT   N x N int32
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <thread>
#include <vector>
#include <atomic>
using namespace std;
static vector<char> slurp(const char* p) {
    FILE* f = fopen(p, "rb");
    if (!f) { perror(p); exit(1); }
    fseek(f, 0, SEEK_END); long n = ftell(f); rewind(f);
    vector<char> v(n);
    if (fread(v.data(), 1, n, f) != (size_t)n) exit(1);
    fclose(f);
    return v;
}
int main(int argc, char** argv) {
    if (argc != 5) return 1;
    const int C = 840, W = 14;
    auto mb = slurp(argv[1]), sb = slurp(argv[2]);
    const int32_t* M = (const int32_t*)mb.data();
    const int maps = mb.size() / 4 / C, N = sb.size() / C;
    vector<uint64_t> B((size_t)N * W);
    for (int i = 0; i < N; i++) for (int c = 0; c < C; c++) if (sb[(size_t)i * C + c]) B[(size_t)i * W + c / 64] |= 1ull << (c % 64);
    vector<int32_t> S((size_t)N * N);
    atomic<int> next{0};
    auto work = [&] {
        for (int i; (i = next++) < N;) {
            vector<int> on;
            for (int c = 0; c < C; c++) if (sb[(size_t)i * C + c]) on.push_back(c);
            vector<int32_t> best(N, 0);
            for (int m = 0; m < maps; m++) {
                uint64_t a[W] = {0};
                for (int c : on) { int d = M[(size_t)m * C + c]; a[d / 64] |= 1ull << (d % 64); }
                for (int j = i; j < N; j++) {
                    const uint64_t* b = &B[(size_t)j * W];
                    int k = 0;
                    for (int w = 0; w < W; w++) k += __builtin_popcountll(a[w] & b[w]);
                    if (k > best[j]) best[j] = k;
                }
            }
            for (int j = i; j < N; j++) S[(size_t)i * N + j] = S[(size_t)j * N + i] = best[j];
        }
    };
    vector<thread> T;
    for (int t = 0; t < atoi(argv[4]); t++) T.emplace_back(work);
    for (auto& t : T) t.join();
    FILE* f = fopen(argv[3], "wb");
    fwrite(S.data(), 4, S.size(), f);
    fclose(f);
}
