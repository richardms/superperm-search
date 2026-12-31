// Isolated Stage 8 hybrid worker. No code here reads or writes MixedResults.
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#endif
#include "reference.hpp"
#include "state.hpp"
#include <filesystem>
#include <memory>
#include <numeric>
#include <csignal>
#include <cstdlib>
#include <cstdio>
#include <system_error>
#include <limits>
namespace fs = std::filesystem;
namespace s8 {
using Timer = std::chrono::steady_clock;
static Timer::time_point deadline;
static volatile std::sig_atomic_t interrupted = 0;
static void signalHandler(int) { interrupted = 1; }
static bool asked() {
    if (interrupted || Timer::now() >= deadline)
        return true;
    for (auto key : {"PCSHARE_REQUEST", "STAGE8_HOLD", "STAGE8_MODAL_HOLD"}) {
        auto p = std::getenv(key);
        if (p && *p && fs::exists(p))
            return true;
    }
    return fs::exists("PAUSE");
}
static double since(Timer::time_point t) {
    return std::chrono::duration<double>(Timer::now() - t).count();
}
static constexpr Wide basis = 14695981039346656037ULL;
static Wide digest(const void *buf, size_t bytes, Wide h = basis) {
    auto p = static_cast<const unsigned char *>(buf);
    while (bytes--)
        h = (h ^ *p++) * 1099511628211ULL;
    return h;
}
static Wide digestString(const std::string &v) { return digest(v.data(), v.size()); }
static void verify(bool ok, const std::string &msg) {
    if (!ok)
        throw std::runtime_error(msg);
}
static int howMany(int b) { return (rootCount - b + 4095) / 4096; }
static void decodeMasks(const State &st, Available &a) {
    std::memcpy(a.seen, st.once, sizeof(st.once));
    std::memcpy(a.twice, st.twice, sizeof(st.twice));
}
static void putMasks(State &st, const Available &a) {
    std::memcpy(st.once, a.seen, sizeof(st.once));
    std::memcpy(st.twice, a.twice, sizeof(st.twice));
}
static void markClass(State &st, Available &a, int c) {
    U &x = st.used[c / 32];
    U m = 1u << (c & 31);
    require(!(x & m));
    x |= m;
    a.add(c);
}
static void stateCheck(const State &st, int n) {
    U m = st.used[23], y = st.used[22];
    verify(depth(m) >= 14 && depth(m) <= 96 && holes(m) <= 69 && peak(m) <= 1000 && ordinal(m, y) < n &&
               lastRow(y) < rows && score(m) >= -72,
           "invalid packed state");
}
static std::string render(const std::string &body) {
    return std::to_string(digestString(body)) + "\n" + body;
}
struct Model {
    Profile profile{0, 8, 1, 0, 0, 0, 24};
    Rules rules{};
    std::unique_ptr<Tables> tables = std::make_unique<Tables>();
    std::vector<Root> frontier;
    std::string initial;
    Model() {
        init();
        setup();
        initMasks();
        prepare8(profile);
        require(profile.altCount == 591 && profile.maxR == 96);
        rules.dynF = profile.dynF[0];
        rules.dynS = profile.dynS[0];
        for (int r = 0; r < MR; r++) {
            rules.floor[r] = profile.floor1[r][0];
            require(rules.floor[r] >= -72);
            rules.later[r] = profile.later[r];
            for (int i = 0; i < 80; i++)
                rules.need[r][i] = uint16_t(profile.need[r][0][i]);
        }
        std::memcpy(tables->support, supports, sizeof(supports));
        for (int m = 0; m < N; m++) {
            const auto &row = row8[m];
            require(row.n == 5);
            State z{};
            Available a{};
            for (int j = 0; j < 6; j++) {
                markClass(z, a, row.colour[j]);
                putMasks(z, a);
                State &delta = tables->change[m * 6 + j];
                delta = z;
                delta.used[22] |= tail(row.end[j], 0);
            }
            for (int j = 0; j < 5; j++)
                for (int l = 0; l < 6; l++) {
                    int start = row.to[j];
                    tables->move[m][j * 6 + l] = U(row8[start].colour[l]) | (U(start * 6 + l) << 10);
                }
        }
        frontier.reserve(rootCount);
        Engine gen(profile);
        gen.jobs = &frontier;
        gen.dfs(0, 1, 0, 0, 0);
        require(frontier.size() == rootCount && gen.count.nodes == 5298651);
        Wide sig = basis;
        auto fold = [&](int x) { sig = (sig ^ U(x)) * 1099511628211ULL; };
        for (const auto &z : frontier) {
            fold(z.r);
            fold(z.s);
            fold(z.x);
            fold(z.peak);
            for (int i = 1; i <= z.r; i++)
                fold(z.start[i] * 8 + z.len[i]);
        }
        verify(sig == signature, "wrong root order");
        std::ostringstream s;
        s << gen.count.nodes << " " << gen.count.hits << " " << gen.count.pass << " " << gen.count.peak
          << "\n"
          << gen.leads.str() << "MASKS\n"
          << gen.samples;
        initial = render(s.str());
        std::cout << "Stage 8 frontier " << sig << " roots " << frontier.size() << " initial "
                  << gen.count.nodes << " target tuples " << profile.altCount << std::endl;
    }
    const Root &get(int b, int k) const { return frontier.at(b + k * 4096); }
    State pack(int b, int k) const {
        const auto &t = get(b, k);
        State st{};
        Available z{};
        int y = -1, h = 0;
        for (int r = 1; r <= t.r; r++) {
            int l = t.len[r];
            h += 6 - l;
            const auto &a = row8[t.start[r]];
            y = a.end[l - 1];
            for (int j = 0; j < l; j++)
                markClass(st, z, a.colour[j]);
        }
        require(t.x == 0 && 5 * t.r - 8 * h == t.s && y >= 0);
        putMasks(st, z);
        st.used[22] |= tail(y, k);
        st.used[23] = meta(t.r, h, t.peak, k);
        stateCheck(st, howMany(b));
        require(score(st.used[23]) == t.s && int(t.peak) == peak(st.used[23]) &&
                ordinal(st.used[23], st.used[22]) == k && lastRow(st.used[22]) == y);
        return st;
    }
    Queue seed(int b) const {
        Queue queue;
        for (int k = 0; k < howMany(b); ++k)
            queue.active.push_back(pack(b, k));
        return queue;
    }
    // Counts and per-root pass totals come from the device. Revisit only
    // passing roots, in original order, to recover the first 16 paths and
    // first 1024 masks. No copied CPU results, no device scheduling order.
    std::string finish(int b, const Result &a, Wide &replayed) const {
        const int n = howMany(b);
        require(std::accumulate(a.byRoot, a.byRoot + n, 0ull) == a.pass);
        require(a.nodes >= a.hits && a.hits >= a.pass && a.peak <= 720);
        Quick e(profile);
        e.maxSamples = 1024;
        e.interrupt = asked;
        std::atomic<LL> beats{0};
        std::atomic<bool> halt{false};
        e.heartbeat = &beats;
        e.stop = &halt;
        for (int k = 0; k < n && e.count.pass < 1024; k++) {
            if (!a.byRoot[k])
                continue;
            if (asked())
                throw Interrupt{};
            LL before = e.count.pass;
            try {
                e.process(get(b, k));
                verify(e.count.pass - before == a.byRoot[k], "wrong GPU root pass count");
            } catch (const EndSamples &) {
                verify(before + a.byRoot[k] >= 1024, "device and CPU disagree on sample root");
                break;
            } catch (const PauseBlock &) {
                throw Interrupt{};
            }
        }
        require(e.count.pass == std::min<Wide>(1024, a.pass) && e.samples.size() == 93 * e.count.pass);
        replayed = e.count.nodes;
        std::ostringstream os;
        os << "mixed8-v1-seven-zero-591-5298651-2854801-4096-" << signature << " " << b << " " << n
           << " " << a.nodes << " " << a.hits << " " << a.pass << " " << a.peak << "\n"
           << e.leads.str() << "MASKS\n"
           << e.samples;
        return render(os.str());
    }
};

// CPU control path. Simulate one warp in scalar C++ and expand in DFS order.
// Compare against the original Engine rather than coupling the test to Quick.
struct PackedTest {
    const Model &m;
    Counts stats;
    LL checks = 0, pruned = 0;
    bool stop = false;
    explicit PackedTest(const Model &mm) : m(mm) {}
    int count(const State &n) {
        U outside[24]{};
        for (int j = 0; j < 16; j++) {
            U z = ~n.twice[j];
            if (j == 15)
                z &= 0xffffff;
            while (z) {
                unsigned long bit = 0;
                _BitScanForward64(&bit, z);
                z &= z - 1;
                const auto &bits = m.tables->support[32 * j + bit];
                for (int a = 0; a < 23; a++)
                    outside[a] |= bits[a];
            }
        }
        int total = 0;
        for (int a = 0; a < 23; a++)
            total += int(__popcnt64(outside[a] & ~n.used[a]));
        return total;
    }
    void dfs(const State &a) {
        U x = a.used[23], y = a.used[22];
        int r = depth(x) + 1, s = score(x), p = peak(x), k = ordinal(x, y);
        int cut = limitAt(m.rules, r, p);
        if (s + 5 < cut)
            return;
        const auto &moves = m.tables->move[lastRow(y)];
        U occupied = 0, choices = 0;
        for (int j = 0; j < 30; j++) {
            int col = moves[j] & 1023;
            if ((a.used[col / 32] >> (col & 31)) & 1u)
                occupied |= 1u << j;
            int l = j % 6 + 1;
            U mask = ((1u << l) - 1) << (j / 6 * 6);
            if (!(occupied & mask) && s + 8 * l - 43 >= cut)
                choices |= 1u << j;
        }
        while (choices && !stop) {
            unsigned long j = 0;
            _BitScanForward64(&j, choices);
            choices &= choices - 1;
            int l = j % 6 + 1, q = s + 8 * l - 43;
            if (++stats.nodes == 1000000) {
                stop = true;
                return;
            }
            State b;
            const auto &delta = m.tables->change[moves[j] >> 10];
            for (int t = 0; t < 22; t++)
                b.used[t] = a.used[t] | delta.used[t];
            b.used[22] = (y & 0xe000ffffu) | delta.used[22];
            b.used[23] = meta(r, holes(x) + 6 - l, q >= m.rules.later[r] ? 1000 : std::max(p, q), k);
            require(score(b.used[23]) == q && ordinal(b.used[23], b.used[22]) == k);
            for (int t = 0; t < 16; t++) {
                b.once[t] = a.once[t] | delta.once[t];
                b.twice[t] = a.twice[t] | delta.twice[t] | (a.once[t] & delta.once[t]);
            }
            int need = needAt(m.rules, r, q);
            if (need || (r >= 40 && r % 6 == 0)) {
                ++checks;
                int c = count(b);
                if (need) {
                    stats.hits++;
                    stats.peak = std::max(stats.peak, c);
                    if (c >= need)
                        stats.pass++;
                }
                if (c < 203) {
                    ++pruned;
                    choices &= ~(63u << (j / 6 * 6));
                    continue;
                }
            }
            dfs(b);
        }
    }
};
static void audit(const Model &m) {
    Wide nodes = 0, hits = 0, pass = 0, checked = 0, pruned = 0;
    for (int b : {153, 17, 416, 280, 3, 106, 4077, 4095}) {
        const auto queue = m.seed(b);
        for (int off : {0, 173, 538}) {
            if (asked())
                throw Interrupt{};
            PackedTest test(m);
            Engine original(m.profile);
            std::atomic<LL> beats{0};
            std::atomic<bool> enough{true};
            original.heartbeat = &beats;
            original.stop = &enough;
            int last = off;
            for (; last < howMany(b) && !test.stop; ++last)
                test.dfs(queue.active[last]);
            int end = off;
            try {
                for (; end < howMany(b); ++end)
                    original.process(m.get(b, end));
            } catch (PauseBlock &) {
                ++end;
            }
            const auto &x = test.stats, &y = original.count;
            verify(last == end && x.nodes == y.nodes && x.hits == y.hits && x.pass == y.pass &&
                       x.peak == y.peak,
                   "CPU simulation disagrees at block " + std::to_string(b) + " start " +
                       std::to_string(off));
            nodes += x.nodes;
            hits += x.hits;
            pass += x.pass;
            checked += test.checks;
            pruned += test.pruned;
            std::cout << "MATCH b" << b << " offset " << off << " nodes " << x.nodes << " hits "
                      << x.hits << " pass " << x.pass << " peak " << x.peak << std::endl;
        }
    }
    verify(checked && pruned && pass, "inadequate host coverage");
    std::cout << "CPU CONTROL PASS 24 windows, nodes " << nodes << " hits " << hits << " pass " << pass
              << " coverage " << checked << " pruned " << pruned << std::endl;
}

static void publish(const fs::path &tmp, const fs::path &name, bool replace = false) {
    if (!replace)
        verify(!fs::exists(name), "existing result " + name.string());
#ifdef _WIN32
    auto flags = MOVEFILE_WRITE_THROUGH | (replace ? MOVEFILE_REPLACE_EXISTING : 0);
    if (!MoveFileExW(tmp.c_str(), name.c_str(), flags))
        throw std::system_error(GetLastError(), std::system_category(), "MoveFileExW");
#else
    fs::rename(tmp, name);
#endif
}
static std::string contents(const fs::path &f) {
    std::ifstream in(f, std::ios::binary);
    verify(bool(in), "cannot read " + f.string());
    std::string data((std::istreambuf_iterator<char>(in)), {});
    verify(!in.bad(), "read error");
    return data;
}
static void put(const fs::path &f, const std::string &body) {
    if (fs::exists(f)) {
        verify(contents(f) == body, "existing file differs " + f.string());
        return;
    }
    fs::path tmp = f;
    tmp += ".new";
    std::ofstream out(tmp, std::ios::binary | std::ios::trunc);
    out.write(body.data(), body.size());
    out.close();
    verify(bool(out) && contents(tmp) == body, "save failed " + f.string());
    publish(tmp, f);
}
struct Header {
    Wide version, tree;
    U block, width, capacity, variant, active, stack;
    Result sums;
};
constexpr Wide fmt = 0x5338435544410001ull;
struct Settings {
    int width = 65536, cap = 6000000, rounds = 64, variant = 1, seconds = 3000;
    std::string name;
    std::vector<int> blocks;
    bool test = false;
};
static void validateQueue(const Queue &q, int b) {
    const Result &a = q.sums;
    verify(a.nodes >= a.hits && a.hits >= a.pass && a.peak <= 720 && a.cuts <= a.nodes,
           "invalid totals");
    verify(std::accumulate(a.byRoot, a.byRoot + howMany(b), 0ull) == a.pass, "passing root totals");
    for (const State &x : q.active)
        stateCheck(x, howMany(b));
    for (const State &x : q.stack)
        stateCheck(x, howMany(b));
}
static Queue loadQueue(const fs::path &f, int block, const Settings &settings) {
    std::ifstream in(f, std::ios::binary);
    Header h{};
    in.read(reinterpret_cast<char *>(&h), sizeof(h));
    verify(in && h.version == fmt && h.tree == signature && h.block == U(block) &&
               h.width == U(settings.width) && h.capacity == U(settings.cap) &&
               h.variant == U(settings.variant) && h.active <= 30 * h.width && h.stack <= h.capacity &&
               h.active + h.stack <= h.capacity,
           "incompatible checkpoint");
    Queue q;
    q.sums = h.sums;
    q.active.resize(h.active);
    q.stack.resize(h.stack);
    Wide value = digest(&h, sizeof(h)), saved = 0;
    for (auto v : {&q.active, &q.stack})
        if (!v->empty()) {
            size_t size = v->size() * sizeof(State);
            in.read(reinterpret_cast<char *>(v->data()), size);
            verify(in.good(), "short checkpoint");
            value = digest(v->data(), size, value);
        }
    in.read(reinterpret_cast<char *>(&saved), sizeof(saved));
    verify(in.good() && value == saved && in.peek() == EOF, "bad checkpoint checksum or size");
    validateQueue(q, block);
    return q;
}
static Queue saveAndRead(const fs::path &f, int b, const Settings &settings, Queue &q) {
    validateQueue(q, b);
    Header h{fmt,
             signature,
             U(b),
             U(settings.width),
             U(settings.cap),
             U(settings.variant),
             U(q.active.size()),
             U(q.stack.size()),
             q.sums};
    fs::path tmp = f;
    tmp += ".new";
    std::ofstream out(tmp, std::ios::binary | std::ios::trunc);
    out.write(reinterpret_cast<const char *>(&h), sizeof(h));
    Wide value = digest(&h, sizeof(h));
    for (auto v : {&q.active, &q.stack})
        if (!v->empty()) {
            size_t size = v->size() * sizeof(State);
            out.write(reinterpret_cast<const char *>(v->data()), size);
            value = digest(v->data(), size, value);
        }
    out.write(reinterpret_cast<const char *>(&value), sizeof(value));
    out.close();
    verify(bool(out), "checkpoint write failed");
    Queue readback = loadQueue(tmp, b, settings);
    publish(tmp, f, true);
    std::cout << "CHECKPOINT OK b" << b << " nodes " << q.sums.nodes << " pending " << h.active + h.stack
              << " checksum " << value << std::endl;
    return readback;
}
static std::string jsonResult(int block, const Result &a, Wide replayed, double replay, double current,
                              double setup, const std::string &content, bool resumed) {
    std::ostringstream rec;
    rec << std::setprecision(12) << "{\n"
        << "  \"block\": " << block << ", \"roots\": " << howMany(block) << ", \"nodes\": " << a.nodes
        << ",\n"
        << "  \"hits\": " << a.hits << ", \"passes\": " << a.pass << ", \"peak\": " << a.peak << ",\n"
        << "  \"coverage_cuts\": " << a.cuts << ", \"steps\": " << a.rounds
        << ", \"max_pending\": " << a.high << ",\n"
        << "  \"gpu_search_seconds\": " << a.gpuSeconds << ", \"cpu_replay_nodes\": " << replayed
        << ",\n"
        << "  \"cpu_replay_seconds\": " << replay << ", \"wall_this_invocation_seconds\": " << current
        << ",\n"
        << "  \"setup_seconds\": " << setup << ", \"resumed\": " << (resumed ? "true" : "false") << ",\n"
        << "  \"bytes\": " << content.size() << ", \"digest\": \"" << digestString(content) << "\"\n}\n";
    return rec.str();
}
static Settings parse(int argc, char **argv) {
    Settings s;
    for (int j = 1; j < argc; j++) {
        auto arg = std::string(argv[j]);
        if (arg == "--roundtrip") {
            s.test = true;
            continue;
        }
        if (arg == "--case" && j + 1 < argc) {
            s.name = argv[++j];
            continue;
        }
        if (arg == "--seconds" && j + 1 < argc) {
            s.seconds = std::stoi(argv[++j]);
            continue;
        }
        if (arg == "--width" && j + 1 < argc) {
            s.width = std::stoi(argv[++j]);
            continue;
        }
        if (arg == "--cap" && j + 1 < argc) {
            s.cap = std::stoi(argv[++j]);
            continue;
        }
        if (arg == "--rounds" && j + 1 < argc) {
            s.rounds = std::stoi(argv[++j]);
            continue;
        }
        if (arg == "--variant" && j + 1 < argc) {
            s.variant = std::stoi(argv[++j]);
            continue;
        }
        verify(arg.find_first_not_of("0123456789") == std::string::npos, "invalid argument");
        int b = std::stoi(arg);
        require(0 <= b && b < 4096 && std::find(s.blocks.begin(), s.blocks.end(), b) == s.blocks.end());
        s.blocks.push_back(b);
    }
    verify(s.seconds >= 2 && s.seconds <= 3210 && (s.variant == 0 || s.variant == 1) &&
               s.width >= 1024 && s.width <= 131072 && s.cap >= 30 * s.width + 30 * levels &&
               s.cap <= 8000000 && s.rounds >= 2 && !(s.rounds % 2) && s.rounds <= 256,
           "bounds");
    verify(!s.blocks.empty() && s.name.size() >= 1 && s.name.size() < 70 &&
               s.name.find_first_not_of(
                   "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ-_") ==
                   std::string::npos,
           "Require --case simple_name and unique block numbers");
    return s;
}
#ifndef S8_HOST_ONLY
static int run(int argc, char **argv) {
#ifdef _WIN32
    const char *control = std::getenv("PCSHARE_REQUEST");
    verify(control && *control, "Windows requires the checkpoint-enabled PC Share launcher");
#endif
    auto start = Timer::now();
    Settings opt = parse(argc, argv);
    deadline = start + std::chrono::seconds(opt.seconds);
    std::signal(SIGINT, signalHandler);
    std::signal(SIGTERM, signalHandler);
    if (asked())
        return 0;
    fs::path dir = fs::path("runs") / opt.name;
    fs::create_directories(dir);
    auto m = std::make_unique<Model>();
    put(dir / "initial.bin", m->initial);
    std::unique_ptr<Device> gpu;
    bool test = opt.test;
    double setup = 0;
    for (int block : opt.blocks) {
        std::string name = "b" + std::to_string(block);
        auto file = dir / (name + ".bin"), cp = dir / (name + ".work"), receipt = dir / (name + ".json");
        if (fs::exists(receipt)) {
            auto content = contents(file);
            size_t nl = content.find('\n');
            verify(nl != std::string::npos && content == render(content.substr(nl + 1)) &&
                       contents(receipt).find("\"digest\": \"" + std::to_string(digestString(content)) +
                                              "\"") != std::string::npos,
                   "prior result did not verify");
            std::cout << "SKIP completed " << name << std::endl;
            continue;
        }
        if (asked()) {
            std::cout << "PAUSED before " << name << std::endl;
            return 0;
        }
        if (!gpu) {
            gpu.reset(openDevice(m->rules, *m->tables, opt.width, opt.cap, opt.rounds, opt.variant));
            setup = since(start);
        }
        auto t = Timer::now();

        bool resumed = fs::exists(cp);
        auto q = resumed ? loadQueue(cp, block, opt) : m->seed(block);
        std::cout << (resumed ? "RESUME " : "BEGIN ") << name << " roots " << howMany(block) << " nodes "
                  << q.sums.nodes << std::endl;
        try {
            if (test && !resumed) {
                try {
                    gpu->solve(q, asked, true);
                } catch (Interrupt &) {
                    q = saveAndRead(cp, block, opt, q);
                    if (asked()) {
                        std::cout << "PAUSED after checkpoint" << std::endl;
                        return 0;
                    }
                    std::cout << "RELOADED " << name << " nodes " << q.sums.nodes << std::endl;
                }
            }
            test = false;
            gpu->solve(q, asked, false);
            validateQueue(q, block);
            require(q.active.empty() && q.stack.empty());
            auto sampleStart = Timer::now();
            Wide replayed = 0;
            std::cout << "GPU FINISHED " << name << " nodes " << q.sums.nodes << " seconds "
                      << q.sums.gpuSeconds << " replaying sample roots" << std::endl;
            auto content = m->finish(block, q.sums, replayed);
            double replay = since(sampleStart);
            put(file, content);
            double wall = since(t);
            put(receipt, jsonResult(block, q.sums, replayed, replay, wall, setup, content, resumed));
            std::cout << "COMPLETE " << name << " nodes " << q.sums.nodes << " hits " << q.sums.hits
                      << " passes " << q.sums.pass << " peak " << q.sums.peak << " gpu_s "
                      << q.sums.gpuSeconds << " replay_s " << replay << " replay_nodes " << replayed
                      << " wall_s " << wall << std::endl;
            if (fs::exists(cp))
                fs::remove(cp);
        } catch (Interrupt &) {
            q = saveAndRead(cp, block, opt, q);
            std::cout << "PAUSED cleanly after bounded batch" << std::endl;
            return 0;
        }
    }
    std::cout << "ALL REQUESTED BLOCKS FINISHED " << since(start) << " s" << std::endl;
    return 0;
}
#endif

#ifdef S8_HOST_ONLY
// Optional independent replay for reviewers without the archived CPU outputs.
// Expand the original graph throughout. No stage-specific GPU table is used
// after the frontier is formed. This command writes to runs/cpu-reference only.
static void cpuReference(const Model &model, int b) {
    auto dir = fs::path("runs") / "cpu-reference";
    fs::create_directories(dir);
    put(dir / "initial.bin", model.initial);
    if (b < 0)
        return;
    verify(b == 153 || b == 17 || b == 416 || b == 280, "unrecognised reference block");
    Engine e(model.profile);
    for (int k = 0; k < howMany(b); ++k) {
        if (asked())
            throw Interrupt{};
        e.process(model.get(b, k));
    }
    std::ostringstream body;
    body << "mixed8-v1-seven-zero-591-5298651-2854801-4096-" << signature << " " << b << " "
         << howMany(b) << " " << e.count.nodes << " " << e.count.hits << " " << e.count.pass << " "
         << e.count.peak << "\n"
         << e.leads.str() << "MASKS\n"
         << e.samples;
    put(dir / ("b" + std::to_string(b) + ".bin"), render(body.str()));
    std::cout << "CPU complete b" << b << " nodes " << e.count.nodes << std::endl;
}

static void checkpointTest(const Model &model) {
    const auto dir = fs::path("runs") / "host-control";
    fs::create_directories(dir);
    Settings opt;
    auto q = model.seed(153);
    q.stack.push_back(q.active.back());
    q.active.pop_back();
    auto file = dir / "test.work";
    Queue copy = saveAndRead(file, 153, opt, q);
    verify(copy.active.size() == q.active.size() && copy.stack.size() == 1 &&
               !std::memcmp(q.active.data(), copy.active.data(), q.active.size() * sizeof(State)) &&
               !std::memcmp(q.stack.data(), copy.stack.data(), sizeof(State)),
           "queue did not round-trip");
    auto rejects = [&](int block) {
        try {
            loadQueue(file, block, opt);
        } catch (const std::runtime_error &) {
            return true;
        }
        return false;
    };
    verify(rejects(17), "accepted wrong block");
    ++opt.width;
    verify(rejects(153), "accepted wrong geometry");
    --opt.width;
    auto bytes = contents(file);
    bytes[sizeof(Header) + 10] ^= 1;
    std::ofstream out(file, std::ios::binary | std::ios::trunc);
    out.write(bytes.data(), bytes.size());
    out.close();
    verify(bool(out) && rejects(153), "accepted corrupted queue");
    fs::resize_file(file, bytes.size() - 1);
    verify(rejects(153), "accepted short queue");
    fs::remove(file);
    std::cout << "CHECKPOINT CONTROL PASS round-trip, wrong block, geometry, corruption and truncation"
              << std::endl;
}
#endif

} // namespace s8
#ifdef S8_HOST_ONLY
int main(int argc, char **argv) {
    try {
        s8::deadline = s8::Timer::now() + std::chrono::seconds(50);
        auto model = std::make_unique<s8::Model>();
        if (argc == 3 && std::string(argv[1]) == "--reference") {
            s8::deadline = s8::Timer::time_point::max();
            s8::cpuReference(*model, std::string(argv[2]) == "initial" ? -1 : std::stoi(argv[2]));
        } else {
            require(argc == 1);
            s8::checkpointTest(*model);
            s8::cpuReference(*model, -1);
            s8::audit(*model);
        }
        return 0;
    } catch (const s8::Interrupt &) {
        std::cout << "Control interrupted" << std::endl;
        return 2;
    } catch (const std::exception &e) {
        std::cerr << "ERROR " << e.what() << std::endl;
        return 1;
    }
}
#else
int main(int argc, char **argv) {
    try {
        return s8::run(argc, argv);
    } catch (const std::exception &error) {
        std::cerr << "ERROR " << error.what() << std::endl;
        return 1;
    }
}
#endif
