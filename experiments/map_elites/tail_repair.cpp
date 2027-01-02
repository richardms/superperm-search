// Replace an entire minimum release interval. The right boundary remains
// the real entry of the final row, including its unchanged row length.
#define BRIDGE_WINDOW_LIBRARY
#include "bridge_window.cpp"

namespace tail {
using namespace attachment;
struct Exterior {
    string prefix, old, suffix;
    bitset<C> outside;
    Exterior(int width, const string &text) {
        string z=parse(text);
        Board b;
        assert(b.replay({0,z}) && b.score==21 && show(z)==text);
        assert(width>=25 && width<=27 && int(z.size())>width+1);
        prefix=z.substr(0,z.size()-width-1);
        old=z.substr(prefix.size(),width);
        suffix=z.substr(z.size()-1);
        int e=0;
        for (char x:prefix)
            e=after(e,x);
        assert(perm[e]=="2415637");
        Board part;
        assert(part.replay({e,old}) && part.score==3 && part.count==5*(width+1)+3);
        for (char x:old)
            e=after(e,x);
        assert(perm[e]=="2134567");
        for (int i=0; i<C; ++i)
            outside[i]=b.mark[i] && !part.mark[i];
    }
};
void scan(const vector<Exterior> &paths,int budget,int delta) {
    Segment seg;
    seg.start=idx.at("2415637");
    seg.target=idx.at("2134567");
    seg.budget=budget;
    int need=5*budget+3+delta;
    Frame frame;
    // A superset of the legal replacements on each input path.
    bitset<C> common;
    common.set();
    for (const auto &p:paths)
        common &= p.outside;
    for (int i=0; i<C; ++i)
        frame.cell[i]=common[i] ? -1 : i;
    // Leave seg.old empty to return every spelling, including the controls.
    Fill fill{seg,frame};
    fill.prepareBounds();
    fill.backwardTable();
    if (!fill.capped)
        fill.visit(seg.start,need,budget,0);
    if (fill.capped) {
        cout << "L " << budget << " " << delta << " " << fill.backward << " " << fill.visits << endl;
        return;
    }
    assert(fill.matches==static_cast<long long>(fill.alternatives.size()));
    set<string> observed;
    long long legal=0, controls=0, passes=0;
    int best=C+1;
    string nearest="-";
    for (const auto &word:fill.alternatives) {
        Board part;
        assert(part.replay({seg.start,word}) && part.count==need && part.score==3+delta);
        int e=seg.start;
        for (char x:word)
            e=after(e,x);
        assert(e==seg.target);
        for (const auto &p:paths) {
            string z=p.prefix+word+p.suffix;
            Board b;
            if (!b.replay({0,z}))
                continue;
            assert(b.score==21+delta && b.count==int(p.outside.count())+need);
            controls+=word==p.old;
            ++legal;
            if (!observed.insert(z).second)
                continue;
            Solver s(z,b,false,200000);
            bitset<C> covered;
            for (int k:s.active)
                if (k<Q || b.score>20)
                    for (int c:pieces[k].rings)
                        covered.set(c);
            int missing=0;
            for (int c=0;c<C;++c)
                missing+=!b.mark[c] && !covered[c];
            if (missing<best) {
                best=missing;
                nearest=show(z);
            }
            int t=b.score-20;
            if (missing || s.n3<t || C-b.count<29*t)
                continue;
            ++passes;
            int result=s.solve(b,t,0);
            if (result) {
                cout << (result>0 ? "W " : "U ") << show(z) << " " << s.word << endl;
                return;
            }
            cout << "P " << b.score << " " << s.best << " " << show(z) << endl;
        }
    }
    int expected=0;
    for (const auto &p:paths)
        expected+=delta==0 && int(p.old.size())+1==budget;
    assert(controls==expected);
    cout << "F " << budget << " " << delta << " " << common.count() << " "
         << fill.backward << " " << fill.visits << " " << fill.matches << " "
         << legal << " " << controls << " " << observed.size() << " "
         << passes << " " << best << " " << nearest << endl;
}
}
int main(int argc,char **argv) {
    assert(argc==3);
    prepare();
    int budget=stoi(argv[1]),delta=stoi(argv[2]);
    assert(budget>=24 && budget<=32 && delta>=-1 && delta<=1);
    vector<tail::Exterior> paths;
    string z;
    int width;
    while (cin>>width>>z)
        paths.emplace_back(width,z);
    assert((paths.size()==88 || paths.size()==2) && cin.eof());
    tail::scan(paths,budget,delta);
}
