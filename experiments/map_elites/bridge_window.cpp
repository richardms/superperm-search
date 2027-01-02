#include "bridge_trace.hpp"

namespace attachment {
struct Segment {
    int start, target, offset, budget = 0;
    string old;
    bitset<C> rings, outside;
    Segment() = default;
    explicit Segment(const string &z, int pad) {
        Board b;
        assert(b.replay({0,z}) && b.score == 21);
        int n = int(z.size());
        vector<int> entry(n+1), owner(C,-1);
        for (int i = 0; i < n; ++i) {
            for (int d = 0; d < D(z[i]); ++d)
                owner[cls[endWord[entry[i]][d]]] = i;
            entry[i+1] = after(entry[i],z[i]);
        }
        int i = owner[636];
        assert(i == owner[228] && i + 4 == owner[678]);
        assert(!b.mark[673] && !b.mark[684]);
        int lo = i - pad, hi = i + 5 + pad;
        assert(lo >= 0 && hi < n);
        offset = lo;
        start = entry[lo];
        target = entry[hi];
        old = z.substr(lo,hi-lo);
        for (int c = 0; c < C; ++c) {
            if (owner[c] >= lo && owner[c] < hi)
                rings.set(c);
            else if (owner[c] >= 0)
                outside.set(c);
        }
        for (char r : old)
            budget += 1 + (J(r) >= 6);
    }
};
struct Frame {
    // The main has already visited every component marked -1.
    Partition cell;
    int unoccupied = 0;
    set<int> ids;
    Frame() = default;
    Frame(const Segment &seg, const Stall &a, int drop) {
        State s = emptyForest();
        for (int p : a.chosen)
            if (p != drop) {
                assert(s.fits(p));
                s.add(p);
            }
        for (int p : {a.bridge,a.cycle}) {
            assert(s.fits(p));
            s.add(p);
        }
        bitset<C+1> occupied;
        for (int c = 0; c < C; ++c)
            if (seg.outside[c]) {
                int r = s.findRoot(c);
                assert(!occupied[r]);
                occupied.set(r);
            }
        for (int c = 0; c < C; ++c) {
            int r = s.findRoot(c);
            cell[c] = occupied[r] ? -1 : r;
            unoccupied += cell[c] == c;
        }
        assert(unoccupied == int(seg.rings.count()) + 5);
        for (int q = 0; q < Q; ++q)
            if (s.fits(q)) {
                int touches = 0;
                for (int c : arcs[q])
                    touches += occupied[s.findRoot(c)];
                if (touches <= 1) {
                    ids.insert(q);
                }
            }
    }
};
// Keep the pieces outside the four-loop cycle and add the needed bridge.
// Pick the last ordinary loop *after* trying the new segment. A free
// component may supply any one of its rings to the main.
struct Fill {
    const Segment &seg;
    const Frame &f;
    bool used[C]{};
    long long visits = 0, matches = 0, changed = 0, hits = 0, control = 0;
    int most = 0;
    bool capped = false;
    long long maxReverse = 40000000, maxForward = 150000000;
    string current;
    vector<string> alternatives;
    vector<array<int,N>> bound;
    // Optimistic upper bound for each suffix, ignoring ring reuse. The
    // terminal entry is the fixed beginning of the original right suffix.
    void prepareBounds() {
        bound.resize(seg.budget+1);
        for (auto &row : bound)
            row.fill(-10000);
        bound[0][seg.target] = 0;
        for (int b = 1; b <= seg.budget; ++b)
            for (int e = 0; e < N; ++e)
                for (int d = 1; d <= 6; ++d) {
                    int last = endWord[e][d-1];
                    if (f.cell[cls[last]] < 0)
                        break;
                    for (int k = 0; k < (b == 1 ? 6 : 30); ++k) {
                        int y = jump[last][k];
                        bound[b][e] = max(bound[b][e], d+bound[b-1-(k>=6)][y]);
                    }
                }
    }
    // Near the end, require a real suffix with this entry and exact length.
    // Its rings may still clash with the prefix. The forward walk checks that.
    static constexpr int lossLimit = 13;
    vector<array<unsigned,N>> possible;
    vector<array<int,30>> previous;
    long long backward = 0;
    void reverseVisit(int end, int budget, int loss) {
        if (++backward > maxReverse) {
            capped = true;
            return;
        }
        possible[budget][end] |= 1u << loss;
        for (int k = 0; k < 30 && !capped; ++k) {
            int b = budget + 1 + (k>=6);
            if (b > seg.budget || loss + (k>=6)*6 > lossLimit)
                break;
            int last = previous[end][k];
            int taken[6], n = 0;
            for (int d = 1; d <= 6; ++d) {
                int u = endWord[last][(7-d)%6];
                int r = f.cell[cls[u]];
                if (r < 0 || used[r])
                    break;
                used[r] = true;
                taken[n++] = r;
                int cost = loss + 6 - d + (k>=6)*6;
                if (cost <= lossLimit)
                    reverseVisit(u,b,cost);
                if (capped)
                    break;
            }
            while (n)
                used[taken[--n]] = false;
        }
    }
    void backwardTable() {
        possible.resize(seg.budget+1);
        previous.resize(N);
        for (auto &a : possible)
            a.fill(0);
        for (int i = 0; i < N; ++i) {
            assert(next2[endWord[i][5]] == i);
            for (int k = 0; k < 30; ++k)
                previous[jump[i][k]][k] = i;
        }
        for (int i = 0; i < N; ++i)
            for (int k = 0; k < 30; ++k)
                assert(jump[previous[i][k]][k] == i);
        reverseVisit(seg.target,0,0);
    }
    void test(int d, int k, int fresh) {
        ++matches;
        changed += fresh > 0;
        most = max(most, fresh);
        auto word = current + row(d,k);
        control += word == seg.old;
        if (word != seg.old)
            alternatives.push_back(word);
        for (int q : f.ids) {
            int contacts = 0;
            for (int c : arcs[q]) {
                int r = f.cell[c];
                contacts += r < 0 || used[r];
            }
            // Six distinct components and only five remain outside the main.
            assert(contacts >= 1);
            if (contacts == 1) {
                ++hits;
                cout << "H " << q << " " << show(word) << endl;
                return;
            }
        }
    }
    void visit(int e, int left, int budget, int fresh) {
        if (++visits > maxForward) {
            capped = true;
            return;
        }
        int take[6], n = 0;
        for (int d = 1; d <= 6 && d <= left && !capped && !hits; ++d) {
            int last = endWord[e][d-1], c = cls[last], root = f.cell[c];
            if (root < 0 || used[root])
                break;
            used[root] = true;
            take[n++] = root;
            fresh += !seg.rings[c];
            for (int k = 0; k < 30; ++k) {
                int remaining = budget - 1 - (k >= 6);
                if (left-d > 6*remaining)
                    break;
                if (remaining > 2*(left-d))
                    continue;
                int y = jump[last][k];
                if (!bound.empty() && bound[remaining][y] < left-d)
                    continue;
                int deficit = 6*remaining - (left-d);
                if (!possible.empty() && deficit <= lossLimit &&
                    !(possible[remaining][y] & (1u << deficit)))
                    continue;
                if (left == d) {
                    if (y == seg.target && !remaining)
                        test(d,k,fresh);
                    if (hits)
                        break;
                } else if (f.cell[cls[y]] >= 0 && !used[f.cell[cls[y]]]) {
                    current += row(d,k);
                    visit(y,left-d,remaining,fresh);
                    current.pop_back();
                    if (capped || hits)
                        break;
                }
            }
        }
        while (n)
            used[take[--n]] = false;
    }
};
void solve(const vector<pair<string,Stall>> &cases, int pad, int drop) {
    Segment ref(cases.front().first,pad);
    Frame f;
    if (drop)
        f = Frame(ref,cases.front().second,drop);
    bitset<C> blocked = ref.outside;
    // Compare the actual entry, exit, old spellings, free component map
    // and eligible extra loops. No inference from equal totals alone.
    for (const auto &p : cases) {
        Segment seg(p.first,pad);
        blocked &= seg.outside;
        assert(seg.start == ref.start && seg.target == ref.target && seg.old == ref.old);
        assert(seg.rings == ref.rings);
        if (drop) {
            Frame a(seg,p.second,drop);
            assert(a.cell == f.cell && a.ids == f.ids);
        }
    }
    if (!drop) {
        for (int i = 0; i < C; ++i)
            f.cell[i] = blocked[i] ? -1 : i;
        f.unoccupied = C-int(blocked.count());
    }
    Fill fill{ref,f};
    if (!drop)
        fill.prepareBounds();
    if (!drop)
        fill.backwardTable();
    fill.visit(ref.start,int(ref.rings.count()),ref.budget,0);
    if (fill.hits)
        return;
    // The relaxed search ignores all earlier pieces and forbids only
    // exterior rings common to all paths. Replay every survivor against
    // each actual exterior, then solve its ordinary tree from scratch.
    if (!drop && !fill.capped)
        for (const string &w : fill.alternatives) {
            cout << "A " << show(w) << '\n';
            for (const auto &p : cases) {
                string z = p.first;
                Segment seg(z,pad);
                z.replace(seg.offset,seg.old.size(),w);
                Board b;
                if (!b.replay({0,z}))
                    continue;
                assert(b.score == 21 && b.count == int(seg.rings.count()+seg.outside.count()));
                int fresh = 0;
                for (int c = 0; c < C; ++c)
                    fresh += b.mark[c] && !seg.rings[c] && !seg.outside[c];
                Solver s(z,b,false,200000);
                bitset<C> covered;
                for (int q : s.active)
                    for (int c : pieces[q].rings)
                        covered.set(c);
                int missing = 0;
                for (int c = 0; c < C; ++c)
                    missing += !b.mark[c] && !covered[c];
                int r = s.solve(b,1,0);
                if (r) {
                    cout << (r > 0 ? "W " : "U ") << show(z) << " " << s.word << endl;
                    return;
                }
                cout << "V " << fresh << " " << s.n3 << " " << missing << " " << s.best
                     << " " << normal(z) << '\n';
            }
        }
    int freeRings = int(count_if(f.cell.begin(),f.cell.end(),[](int x){return x>=0;}));
    cout << "F " << cases.size() << " " << pad << " " << drop << " " << ref.rings.count()
         << " " << ref.budget << " " << f.unoccupied << " " << freeRings << " " << f.ids.size()
         << " " << fill.backward << " " << fill.visits << " " << fill.matches << " " << fill.changed << " " << fill.most
         << " " << fill.control << " " << fill.hits << " " << fill.capped << endl;
}
} // namespace attachment
#ifndef BRIDGE_WINDOW_LIBRARY
int main(int argc, char **argv) {
    assert(argc == 3);
    prepare();
    vector<pair<string,attachment::Stall>> cases;
    string z;
    while (cin >> z)
        cases.push_back(attachment::trace(z));
    assert(!cases.empty());
    int drop = stoi(argv[2]);
    assert(stoi(argv[1]) >= 0 && stoi(argv[1]) <= 12);
    assert(drop == 0 || drop == 468 || drop == 670 || drop == 712);
    attachment::solve(cases,stoi(argv[1]),drop);
}
#endif
