// Included by replay_rings.cpp after the mark graph and prices are defined.
// The 16-row ring is the one case where an open path can reach the price
// threshold. Recover whole mains by extending qualifying suffixes backwards.
struct Main16 {
    Weighted& w;
    struct Suffix { int gain, cost; vector<int> marks; };
    struct Arc { int from, surcharge; };
    vector<Suffix> seeds;
    vector<Arc> incoming[N];
    int path[K+1]{}, upper[N]{};
    uint64_t endings = 0, exact = 0, eligible = 0;
    int bestUnion = 0;

    explicit Main16(Weighted& prices) : w(prices) {}

    // v is the last mark of a trial suffix. Before a step to u, deduct the
    // surcharge on departure. upper[u] bounds the gain of any path prepended
    // to u, including the step to u but not the price or cost of u itself.
    void visit(int v, int gain, int n, int cost, int first) {
        gain += w.p[w.g[v]] - w.fee;
        if (gain <= 0) return;
        ++w.count;
        w.peak = max(w.peak, gain);
        w.seen[w.g[v]] = true;
        path[n++] = v;
        // A shortest qualifying suffix cannot still qualify without mark 1.
        if (gain >= w.target && gain - first < w.target)
            seeds.push_back({gain, cost, {path, path+n}});
        auto extend = [&](int u, int extra) {
            if (w.blocked[u] || w.seen[w.g[u]]) return;
            int balance = gain - extra*w.fee;
            upper[u] = max(upper[u], balance);
            visit(u, balance, n, cost + 1 + extra, n == 1 ? balance : first);
        };
        extend(graph[v].next, 0);
        if (gain > w.fee) {
            int limit = gain > 2*w.fee ? 28 : 5;
            for (int i = 0; i < limit; ++i) extend(graph[v].join[i], i < 5 ? 1 : 2);
        }
        w.seen[w.g[v]] = false;
    }

    void cover(int gain) {
        bitset<K+1> outside;
        int need = w.base, count = 0;
        for (const auto& e : w.options) {
            int hits = 0;
            for (int c : e.cells) if (w.seen[c] && ++hits > 1) break;
            if (hits > 1) continue;
            if (++count <= 7) need += e.loss; // options sorted by increasing loss
            for (int c : e.cells) if (!w.seen[c]) outside.set(c);
        }
        if (count < 7 || gain < need) return;
        ++eligible;
        bestUnion = max(bestUnion, int(outside.count()));
        check(outside.count() < 7*29, "possible main with the 16-row ring");
    }

    void prepend(int v, int gain, int n, int cost) {
        if (gain >= w.target) {
            ++endings;
            // After the ring, seven complete pieces and B pure loops,
            // m = 633 - 7*29 - 5B, C = 755 - 7*35 - 6B.
            if (6*n - 5*cost == 30) {
                ++exact;
                cover(gain);
            }
        }
        if (n == 430) return;
        for (auto arc : incoming[v]) {
            if (gain + w.peak - arc.surcharge*w.fee < w.target) break;
            int u = arc.from, c = w.g[u];
            int next = gain + w.p[c] - (1 + arc.surcharge)*w.fee;
            if (next + upper[u] < w.target || w.seen[c] || w.blocked[u]) continue;
            w.seen[c] = true;
            prepend(u, next, n+1, cost + 1 + arc.surcharge);
            w.seen[c] = false;
        }
    }

    void run() {
        check(w.options.size() == 220 && w.target == 97024, "16-row pricing");
        // Reduce first marks only by relabellings preserving the fixed marks
        // and every group price. The fixed ring's internal order is immaterial
        // to this test, which uses only its occupied marks and classes.
        vector<array<int,N>> images;
        bool start[N];
        for (int i = 0; i < N; ++i) start[i] = !w.blocked[i];
        for (const string& label : word) {
            array<int,N> image;
            bool valid = true;
            for (int i = 0; i < N; ++i) {
                auto s = word[i];
                for (char& c : s) c = label[c-'1'];
                int j = image[i] = id.at(s);
                if (w.blocked[i] != w.blocked[j] || w.p[w.g[i]] != w.p[w.g[j]]) {
                    valid = false;
                    break;
                }
            }
            if (!valid) continue;
            images.push_back(image);
            for (int i = 0; i < N; ++i) if (image[i] < i) start[i] = false;
        }
        check(images.size() == 4, "unexpected price symmetry");
        for (int v = 0; v < N; ++v) if (start[v]) visit(v, 0, 0, 1, 0);
        // A shift >=5 charges at least 3 fees. It cannot occur even
        // between two maximal open segments in a qualifying main.
        check(w.peak < 3*w.fee && 2*w.peak - 3*w.fee < w.target, "large jump cutoff");
        for (const auto& image : images)
            for (int i = 0; i < N; ++i) upper[image[i]] = max(upper[image[i]], upper[i]);
        for (int v = 0; v < N; ++v) incoming[graph[v].next].push_back({v, 0});
        for (int i = 0; i < 28; ++i)
            for (int v = 0; v < N; ++v)
                incoming[graph[v].join[i]].push_back({v, i < 5 ? 1 : 2});
        for (const auto& s : seeds) {
            for (int v : s.marks) w.seen[w.g[v]] = true;
            prepend(s.marks.front(), s.gain, int(s.marks.size()), s.cost);
            for (int v : s.marks) w.seen[w.g[v]] = false;
        }
        cout << "witness rows 16 g 8 peak " << w.peak << " required " << w.target
             << " suffixes " << seeds.size() << " endings " << endings
             << " exact " << exact << " eligible " << eligible
             << " max_union " << bestUnion << " required_union 203" << endl;
        check(w.peak == 117191 && seeds.size() == 56434 && endings == 95312
              && exact == 4237 && eligible == 94 && bestUnion == 175, "16-row replay changed");
    }
};

void sixteen(Weighted& w) {
    Main16(w).run();
}
