// Rebuild a release interval while keeping both exterior paths fixed.
#define BRIDGE_WINDOW_LIBRARY
#include "bridge_window.cpp"

namespace tail {
using namespace attachment;
struct Exterior {
    string prefix, old, suffix;
    bitset<C> outside;
    int start=0, target=0, localScore=0, totalScore=0, units=0;
    Exterior(int key, const string &text, int middle) {
        string z=parse(text);
        Board b;
        assert(b.replay({0,z}) && show(z)==text);
        totalScore=b.score;
        int n=int(z.size());
        int end=middle ? (middle==66 ? 81 : 84) : n-1;
        int begin=middle ? middle : end-key;
        assert(0<begin && begin<end && end<n);
        prefix=z.substr(0,begin);
        old=z.substr(begin,end-begin);
        suffix=z.substr(end);
        for (char x:prefix)
            start=after(start,x);
        Board part;
        assert(part.replay({start,old}));
        localScore=part.score;
        target=start;
        for (char x:old) {
            target=after(target,x);
            units+=1+(J(x)>=6);
        }
        assert(part.count==5*units+localScore);
        if (middle) {
            assert(totalScore==20 && key>=3580 && key<4475);
            if (middle==66)
                assert(perm[start]=="2415736" && perm[target]=="2435167" &&
                       units==16 && localScore==2);
        } else {
            assert(totalScore==21 && key>=25 && key<=27);
            assert(perm[start]=="2415637" && perm[target]=="2134567" &&
                   units==key+1 && localScore==3);
        }
        for (int i=0; i<C; ++i)
            outside[i]=b.mark[i] && !part.mark[i];
    }
};
void scan(const vector<Exterior> &paths,int budget,int delta) {
    Segment seg;
    const auto &first=paths.front();
    seg.start=first.start;
    seg.target=first.target;
    for (const auto &p:paths) {
        assert(p.start==seg.start && p.target==seg.target);
        assert(p.localScore==first.localScore && p.totalScore==first.totalScore);
    }
    seg.budget=budget;
    int need=5*budget+first.localScore+delta;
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
        assert(part.replay({seg.start,word}) && part.count==need && part.score==first.localScore+delta);
        int e=seg.start;
        for (char x:word)
            e=after(e,x);
        assert(e==seg.target);
        for (const auto &p:paths) {
            string z=p.prefix+word+p.suffix;
            Board b;
            if (!b.replay({0,z}))
                continue;
            assert(b.score==first.totalScore+delta && b.count==int(p.outside.count())+need);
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
        expected+=delta==0 && p.units==budget;
    assert(controls==expected);
    cout << "F " << budget << " " << delta << " " << common.count() << " "
         << fill.backward << " " << fill.visits << " " << fill.matches << " "
         << legal << " " << controls << " " << observed.size() << " "
         << passes << " " << best << " " << nearest << endl;
}
}
int main(int argc,char **argv) {
    assert(argc==3 || argc==4);
    prepare();
    int budget=stoi(argv[1]),delta=stoi(argv[2]);
    int middle=argc==4 ? stoi(argv[3]) : 0;
    if (middle) {
        assert(middle==66 || middle==63 || middle==60 || middle==57);
        assert(budget>=12 && budget<=32 && delta>=0 && delta<=2);
    } else {
        assert(budget>=24 && budget<=32 && delta>=-1 && delta<=1);
    }
    vector<tail::Exterior> paths;
    string z;
    int key;
    while (cin>>key) {
        if (!(cin>>z))
            return 2;
        paths.emplace_back(key,z,middle);
    }
    assert(cin.eof() && (middle ? paths.size()==9 : (paths.size()==88 || paths.size()==2)));
    tail::scan(paths,budget,delta);
}
