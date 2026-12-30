// Score changes to the parent's initial masks along the recorded failure traces.
// A class still occupied in the result contributes no change in that bit.
// A changed loop incident to both edited regions can count for both edits.
struct TraceFields {
    using Loops = bitset<Q>;
    Mask path, classes[2];
    Loops usable, loops[2];

    static bool available(const Board &b, int q) {
        if (b.ban[q])
            return false;
        int hits = 0;
        for (int c : arcs[q])
            hits += b.mark[c];
        return hits <= 1;
    }

    TraceFields(int id, const string &z) {
        static auto fields = []() {
            ifstream f("trace.txt");
            vector<string> lines;
            string s;
            while (getline(f, s))
                lines.push_back(s);
            assert(lines.size() == 607 || lines.size() == 554);
            return lines;
        }();
        istringstream input(fields.at(id));
        for (int j = 0; j < 2; ++j) {
            int n, k;
            assert(input >> n);
            while (n--) {
                assert(input >> k);
                classes[j].set(k);
            }
            assert(input >> n);
            while (n--) {
                assert(input >> k);
                loops[j].set(k);
            }
        }
        Board original;
        assert(original.replay({0, z}));
        for (int c = 0; c < C; ++c)
            path[c] = original.mark[c];
        for (int q = 0; q < Q; ++q)
            usable[q] = available(original, q);
    }

    void emit(const Change &a, const Change &b, const vector<Mask> &marked, const Board &result,
              bool hit) const {
        // We record the four weights even for placements that failed.
        // The success flag is used only to join back to the earlier verdicts.
        Mask changed = path;
        for (int c = 0; c < C; ++c)
            if (result.mark[c])
                changed.flip(c);
        Loops loopChange;
        for (int q = 0; q < Q; ++q)
            loopChange[q] = usable[q] != available(result, q);
        cout << "T";
        for (auto t : {&a, &b}) {
            Mask region = t->add;
            for (int i = t->i; i < t->k; ++i)
                region |= marked[i];
            Loops nearby;
            for (int q = 0; q < Q; ++q)
                if (loopChange[q])
                    for (int c : arcs[q])
                        if (region[c]) {
                            nearby.set(q);
                            break;
                        }
            for (int j = 0; j < 2; ++j)
                cout << " "
                     << ((changed & classes[j] & region).count() + (nearby & loops[j]).count());
        }
        cout << " " << int(hit) << "\n";
    }
};
