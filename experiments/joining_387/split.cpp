// Remove one complete circular order; allow its seven visits to be spelled
// as two independently inserted fragments rather than one atomic run.
#define JOINING_387_RELOCATE_LIBRARY
#include "relocate.cpp"
struct Split {
    int delta=INF, g=-1, h=-1;
    bool second_first=false;
    Block a,b;
};
int main(int argc,char**argv) {
    assert(argc==3);
    string w;ifstream(argv[1])>>w;
    auto blocks=runs(w);assert(assemble(blocks)==w);
    init(blocks);
    int n=blocks.size(),tested=0,cuts=0,fixed_gain=0,split_gain=0,split_over_fixed=0;
    int fixed_best=w.size(),split_best=w.size();
    for(int at=1;at+1<n;at++){
        if(blocks[at].visits.size()!=7)continue;
        vector<Block> back=blocks;
        back.erase(back.begin()+at);
        const int saved=int(w.size())-int(assemble(back).size());
        vector<int> l,r,old;
        for(int g=0;g+1<int(back.size());g++){
            l.push_back(ix.at(back[g].visits.back()));r.push_back(ix.at(back[g+1].visits.front()));
            old.push_back(d(l.back(),r.back()));
        }
        int intact=INF;
        for(const auto &v:variants[at])for(int g=0;g<int(l.size());g++)
            intact=min(intact,6+d(l[g],v.first)+d(v.last,r[g])-old[g]);
        assert(intact<=saved);
        tested++;fixed_gain+=intact<saved;fixed_best=min(fixed_best,int(w.size())-saved+intact);
        Split best;
        // Every rotation and every non-empty bipartition into consecutive visits.
        for(const auto &v:variants[at])for(int cut=1;cut<7;cut++){
            cuts++;
            Block a{{v.block.visits.begin(),v.block.visits.begin()+cut}};
            Block b{{v.block.visits.begin()+cut,v.block.visits.end()}};
            int af=ix.at(a.visits.front()),al=ix.at(a.visits.back()),bf=ix.at(b.visits.front()),bl=ix.at(b.visits.back());
            array<Choice,2> ac{},bc{};
            // Internal transition count is 5, not 6, for two nonempty fragments.
            const int internal=5;
            auto update=[&](int delta,int g,int h,bool bf_first) {
                if(delta+internal<best.delta)best={delta+internal,g,h,bf_first,a,b};
            };
            for(int g=0;g<int(l.size());g++){
                top2(ac,{d(l[g],af)+d(al,r[g])-old[g],g,0});
                top2(bc,{d(l[g],bf)+d(bl,r[g])-old[g],g,0});
                update(d(l[g],af)+d(al,bf)+d(bl,r[g])-old[g],g,g,false);
                update(d(l[g],bf)+d(bl,af)+d(al,r[g])-old[g],g,g,true);
            }
            for(auto x:ac)for(auto y:bc)
                if(x.gap>=0&&y.gap>=0&&x.gap!=y.gap)update(x.delta+y.delta,x.gap,y.gap,false);
        }
        assert(best.delta<=intact);
        split_over_fixed+=best.delta<intact;
        split_gain+=best.delta<saved;
        int length=int(w.size())-saved+best.delta;
        if(length<split_best){
            vector<Block> candidate;
            for(int g=0;g<int(back.size());g++){
                candidate.push_back(back[g]);
                if(best.g==best.h&&g==best.g&&best.second_first){
                    candidate.push_back(best.b);candidate.push_back(best.a);
                }else{
                    if(g==best.g)candidate.push_back(best.a);
                    if(g==best.h)candidate.push_back(best.b);
                }
            }
            string s=assemble(candidate);assert(int(s.size())==length);
            set<string> seen;
            for(int i=0;i+N<=int(s.size());i++){auto z=s.substr(i,N),p=z;sort(p.begin(),p.end());if(p=="0123456")seen.insert(z);}
            assert(seen.size()==5040);
            split_best=length;
            ofstream(string(argv[2])+".split.txt")<<s<<"\n";
        }
    }
    cout<<"removed_orders "<<tested<<" split_cuts "<<cuts<<" intact "<<fixed_best<<" "<<fixed_gain
        <<" split "<<split_best<<" "<<split_gain<<" split_over_intact "<<split_over_fixed<<"\n";
}
