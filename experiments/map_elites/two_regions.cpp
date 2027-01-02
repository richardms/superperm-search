// Two disjoint intervals share a fixed exterior. Row offsets are zero-based.
#define BRIDGE_WINDOW_LIBRARY
#include "bridge_window.cpp"

namespace paired {
using namespace attachment;
using Mask = bitset<C>;
const string altText = "626664664[312]6[312]366646663[312]6[312]46646666[4321]666";
struct Route {
    string z;
    vector<int> entry;
    vector<Mask> prefix;
    int lo, hi, n;
    explicit Route(const string &text, bool changed) {
        z = parse(text);
        if (changed) {
            z = flip({0,z}).z;
            string a = parse(altText);
            lo = int(z.find(a));
            assert(lo >= 0 && z.find(a,lo+1) == string::npos);
            hi = lo + int(a.size());
        } else {
            Segment s(z,12);
            lo = s.offset;
            hi = lo + int(s.old.size());
        }
        Board b;
        assert(b.replay({0,z}) && b.score == 21);
        n = int(z.size());
        entry.resize(n+1);
        prefix.resize(n+1);
        for (int i=0; i<n; ++i) {
            entry[i+1] = after(entry[i],z[i]);
            prefix[i+1] = prefix[i];
            for (int j=0; j<D(z[i]); ++j)
                prefix[i+1].set(cls[endWord[entry[i]][j]]);
        }
        assert(int(prefix.back().count()) == b.count && hi < n);
    }
    Segment slice(int i, int j) const {
        assert(0 <= i && i < j && j < n);
        Segment s;
        s.start = entry[i];
        s.target = entry[j];
        s.old = z.substr(i,j-i);
        s.offset = i;
        s.rings = prefix[j]^prefix[i];
        s.outside = prefix.back()^s.rings;
        for (char x : s.old)
            s.budget += 1 + (J(x)>=6);
        return s;
    }
    Mask missing(int skip, int end) const {
        Cover c;
        for (int i=0; i<n; ++i)
            if (i<skip || i>=end)
                for (int j=0; j<D(z[i]); ++j)
                    assert(c.take(endWord[entry[i]][j]));
        if (skip==end) {
            Board b;
            assert(b.replay({0,z}));
            Solver s(z,b,false,200000);
            c.verify(s,b);
        }
        Mask m;
        for (int i=0; i<C; ++i)
            m[i] = c.degree[i]==0;
        assert(int(m.count())==c.missing);
        return m;
    }
};
void profile(const vector<string> &paths) {
    Mask common, any;
    common.set();
    for (const auto &text : paths) {
        Route r(text,true);
        auto m = r.missing(0,0);
        common &= m;
        any |= m;
        auto left = m & r.missing(0,r.lo);
        auto right = m & r.missing(r.hi,r.n-1);
        cout << "M " << r.n << " " << r.lo << " " << r.hi << " " << m.count()
             << " " << left.count() << " " << right.count() << '\n';
    }
    cout << "I " << any.count() << " " << common.count();
    for (int i=0; i<C; ++i)
        if (common[i])
            cout << " " << i;
    cout << endl;
}

// With pad=-1 keep the discovered rerouting fixed and edit the left
// interval only. Otherwise free BOTH intervals before growing the left.
// The right walk uses the actual replacement's rings as its exterior.
struct Plan {
    int id, source, offset, width, pad, transfer, units, delta, limit;
};
struct Search {
    const Route &r;
    Plan p;
    long long backward=0, forward=0, truncated=0, fills=0, first=0, pairs=0;
    long long passed=0, changed=0, exchanged=0;
    int gap=C+1, best=C+1, forced=-1;
    string nearest;
    bool halt=false;
    long long jointTotal=0, rejected=0;
    vector<string> replacements(Segment s, const Mask &outside, int shift, int gain) {
        int needed = int(s.rings.count()) + 5*shift + gain;
        s.budget += shift;
        if (needed<1 || needed>6*s.budget || s.budget>2*needed)
            return {};
        Frame f;
        for (int i=0; i<C; ++i)
            f.cell[i] = outside[i] ? -1 : i;
        Fill a{s,f};
        a.maxReverse = min(p.limit,40000000);
        a.maxForward = p.limit;
        a.prepareBounds();
        a.backwardTable();
        if (!a.capped)
            a.visit(s.start,needed,s.budget,0);
        ++fills;
        backward += a.backward;
        forward += a.visits;
        truncated += a.capped;
        if (!a.capped)
            assert(a.control == (!shift && !gain && (s.rings&outside).none()));
        return move(a.alternatives);
    }
    void examine(const string &z, bool cross) {
        Board b;
        assert(b.replay({0,z}) && b.score == 21+p.delta);
        assert(b.count == int(r.prefix.back().count())+p.delta);
        ++pairs;
        exchanged += cross;
        bool different=false;
        for (int i=0; i<C; ++i)
            different |= b.mark[i] != r.prefix.back()[i];
        changed += different;
        Solver s(z,b,false,200000);
        Mask seen;
        for (int i : s.active)
            for (int c : pieces[i].rings)
                seen.set(c);
        int missing=0;
        for (int i=0; i<C; ++i)
            missing += !b.mark[i] && !seen[i];
        if (missing < gap) {
            gap = missing;
            nearest = show(z);
        }
        int cycles=b.score-20;
        if (missing || s.n3<cycles || C-b.count<29*cycles)
            return;
        ++passed;
        int result=s.solve(b,cycles,0);
        if (result) {
            cout << (result>0 ? "W " : "U ") << p.id << " " << show(z) << " " << s.word << endl;
            halt=true;
            return;
        }
        best=min(best,s.best);
        cout << "P " << p.id << " " << b.score << " " << s.best << " " << normal(z) << '\n';
    }
    void run() {
        const bool fixed = p.pad<0;
        int i=p.offset, j=i+p.width;
        Segment left=r.slice(i,j);
        int a=fixed ? r.lo : r.lo+12-p.pad;
        int b=fixed ? r.hi : a+5+2*p.pad;
        assert(j<=a && b<r.n);
        Segment right=r.slice(a,b);
        Mask exterior=left.outside;
        if (!fixed)
            exterior ^= right.rings;
        else
            forced=int((r.missing(0,0)&r.missing(i,j)).count());
        auto x=replacements(left,exterior,p.units,p.transfer);
        first=x.size();
        // With many left spellings, enumerate right spellings once, then
        // test the exact intersection. Otherwise prune them during growth.
        const bool join = !fixed && first > 3;
        vector<pair<string,Mask>> ways;
        if (join) {
            auto y = replacements(right,exterior,-p.units,p.delta-p.transfer);
            for (auto &w : y) {
                Mask visited;
                for (auto step : walk(w,right.start,false))
                    visited.set(cls[step.first]);
                ways.emplace_back(move(w),visited);
            }
        }
        if (join)
            jointTotal=first*static_cast<long long>(ways.size());
        // A deeper replay raises the pairing cap as well as the walk cap.
        const long long maxPairs = p.limit>=40000000 ? 500000000 : 2000000;
        long long comparisons=0;
        bool stop=false;
        for (auto &l : x) {
            if (stop)
                break;
            if (passed>=500 || pairs>=25000) {
                ++truncated;
                break;
            }
            string z=r.z;
            if (fixed) {
                z.replace(i,j-i,l);
                examine(z,false);
            } else {
                Mask taken;
                for (auto step : walk(l,left.start,false))
                    taken.set(cls[step.first]);
                assert((taken&exterior).none());
                if (!join) {
                    ways.clear();
                    auto y=replacements(right,exterior|taken,-p.units,p.delta-p.transfer);
                    for (auto &w : y) {
                        Mask visited;
                        for (auto step : walk(w,right.start,false))
                            visited.set(cls[step.first]);
                        ways.emplace_back(move(w),visited);
                    }
                }
                for (auto &item : ways) {
                    if (++comparisons>maxPairs || passed>=500 || pairs>=25000) {
                        stop=true;
                        ++truncated;
                        break;
                    }
                    if ((taken&item.second).any()) {
                        ++rejected;
                        continue;
                    }
                    const string &w=item.first;
                    z=r.z;
                    z.replace(a,b-a,w);
                    z.replace(i,j-i,l);
                    bool cross=(taken&right.rings).any();
                    cross |= (left.rings&item.second).any();
                    examine(z,cross);
                    if (halt)
                        return;
                }
            }
            if (halt)
                return;
        }
        if (join && !truncated)
            assert(jointTotal==rejected+pairs);
        cout << "F " << p.id << " " << forced << " " << fills << " " << backward << " "
             << forward << " " << truncated << " " << first << " " << pairs << " "
             << exchanged << " " << changed << " " << passed << " " << gap << " "
             << best << " " << (nearest.empty() ? "-" : nearest) << endl;
    }
};
}
int main(int argc, char **argv) {
    prepare();
    if (argc==1) {
        vector<string> paths;
        string z;
        while (cin >> z)
            paths.push_back(z);
        assert(!paths.empty());
        paired::profile(paths);
        return 0;
    }
    assert(argc==2 && (string(argv[1])=="run" || string(argv[1])=="audit"));
    paired::Plan p;
    string text;
    while (cin >> p.id >> p.source >> p.offset >> p.width >> p.pad >> p.transfer
               >> p.units >> p.delta >> p.limit >> text) {
        assert(p.pad>=-1 && p.pad<=12 && p.delta>=-1 && p.delta<=2);
        if (p.pad==-1)
            assert(p.transfer==p.delta && !p.units);
        paired::Route r(text,p.pad==-1);
        paired::Search s{r,p};
        s.run();
        if (s.halt)
            return 0;
        if (string(argv[1])=="audit")
            cout << "J " << p.id << " " << s.jointTotal << " " << s.rejected << endl;
    }
    assert(cin.eof());
}
