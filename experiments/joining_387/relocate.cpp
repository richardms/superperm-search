// Two selected runs may be reinserted anywhere between the fixed first and last runs.
// Built with the local rejoining primitives; no production search involved.
#define JOINING_387_LIBRARY
#include "rejoin.cpp"
#include <unordered_map>
struct Choice {int delta=INF, gap=-1, variant=-1;};
struct Move {int cost=INF,ga=-1,gb=-1,va=-1,vb=-1;bool bfirst=false;};
vector<string> perms;
unordered_map<string,int> ix;
vector<unsigned char> distance_table;
int d(int a,int b){return distance_table[a*5040+b];}
struct V {int first,last;Block block;};
vector<vector<V>> variants;
void init(const vector<Block>&blocks) {
    string p="0123456";
    do{ix[p]=perms.size();perms.push_back(p);}while(next_permutation(p.begin(),p.end()));
    distance_table.resize(5040*5040);
    // integer overlap comparisons equivalent to jump, including full-cycle rotation.
    int pre[5040][7],suf[5040][7];
    for(int j=0;j<5040;j++){
        pre[j][0]=suf[j][0]=0;int power=1;
        for(int k=1;k<=6;k++){
            pre[j][k]=pre[j][k-1]*7+perms[j][k-1]-'0';
            suf[j][k]=suf[j][k-1]+power*(perms[j][7-k]-'0');power*=7;
        }
    }
    for(int a=0;a<5040;a++)for(int b=0;b<5040;b++){
        int z=6;while(z&&suf[a][z]!=pre[b][z])z--;
        distance_table[a*5040+b]=7-z;
    }
    for(auto b:blocks){
        vector<V> v;
        for(int k=0;k<(b.visits.size()==7?7:1);k++){
            v.push_back({ix.at(b.visits.front()),ix.at(b.visits.back()),b});
            rotate(b.visits.begin(),b.visits.begin()+1,b.visits.end());
        }
        variants.push_back(v);
    }
}
Choice insertion(int b,int l,int r,int gap,bool flex) {
    Choice best;
    const int before=d(l,r);
    for(int i=0;i<(flex?int(variants[b].size()):1);i++){
        const auto &v=variants[b][i];int x=d(l,v.first)+d(v.last,r)-before;
        if(x<best.delta)best={x,gap,i};
    }return best;
}
void top2(array<Choice,2>&top,Choice q){
    if(q.delta<top[0].delta){top[1]=top[0];top[0]=q;}
    else if(q.delta<top[1].delta)top[1]=q;
}
struct Case {vector<int> backbone;int saved=0;};
Case remove_pair(int a,int b,int n) {
    Case c;
    for(int j=0;j<n;j++)if(j!=a&&j!=b)c.backbone.push_back(j);
    int old=0,now=0;
    // only adjacent edges change, but a simple full sum keeps the accounting transparent.
    for(int j=0;j+1<n;j++)old+=d(variants[j][0].last,variants[j+1][0].first);
    for(int k=0;k+1<int(c.backbone.size());k++)now+=d(variants[c.backbone[k]][0].last,variants[c.backbone[k+1]][0].first);
    c.saved=old-now;
    return c;
}
Move price_pair(int a,int b,const Case&c,bool flex){
    array<Choice,2> ac{},bc{};
    const auto &av=variants[a],&bv=variants[b];
    int na=flex?av.size():1,nb=flex?bv.size():1;
    int inter[2][7][7],min_inter[2]={INF,INF};
    for(int i=0;i<na;i++)for(int j=0;j<nb;j++){
        inter[0][i][j]=d(av[i].last,bv[j].first);
        inter[1][i][j]=d(bv[j].last,av[i].first);
        min_inter[0]=min(min_inter[0],inter[0][i][j]);min_inter[1]=min(min_inter[1],inter[1][i][j]);
    }
    Move best;
    // A single shared gap: evaluate both orderings and every allowed rotation.
    for(int g=0;g+1<int(c.backbone.size());g++){
        int l=variants[c.backbone[g]][0].last,r=variants[c.backbone[g+1]][0].first;
        top2(ac,insertion(a,l,r,g,flex));top2(bc,insertion(b,l,r,g,flex));
        int al[7],ar[7],bl[7],br[7],ml[2]={INF,INF},mr[2]={INF,INF};
        for(int i=0;i<na;i++){al[i]=d(l,av[i].first);ar[i]=d(av[i].last,r);ml[0]=min(ml[0],al[i]);mr[0]=min(mr[0],ar[i]);}
        for(int j=0;j<nb;j++){bl[j]=d(l,bv[j].first);br[j]=d(bv[j].last,r);ml[1]=min(ml[1],bl[j]);mr[1]=min(mr[1],br[j]);}
        int old=d(l,r);
        if(ml[0]+min_inter[0]+mr[1]-old<best.cost)
            for(int i=0;i<na;i++)for(int j=0;j<nb;j++){
                int z=al[i]+inter[0][i][j]+br[j]-old;
                if(z<best.cost)best={z,g,g,i,j,false};
            }
        if(ml[1]+min_inter[1]+mr[0]-old<best.cost)
            for(int i=0;i<na;i++)for(int j=0;j<nb;j++){
                int z=bl[j]+inter[1][i][j]+ar[i]-old;
                if(z<best.cost)best={z,g,g,i,j,true};
            }
    }
    // Different gaps: only the two cheapest choices per run are needed.
    for(auto x:ac)for(auto y:bc)if(x.gap>=0&&y.gap>=0&&x.gap!=y.gap&&x.delta+y.delta<best.cost)
        best={x.delta+y.delta,x.gap,y.gap,x.variant,y.variant,false};
    assert(best.ga>=0&&best.gb>=0);
    return best;
}
string spell(int a,int b,const Case&c,const Move&m){
    vector<Block> q;
    for(int i=0;i<int(c.backbone.size());i++){
        q.push_back(variants[c.backbone[i]][0].block);
        if(m.ga==m.gb&&m.ga==i&&m.bfirst){
            q.push_back(variants[b][m.vb].block);q.push_back(variants[a][m.va].block);
        }else{
            if(m.ga==i)q.push_back(variants[a][m.va].block);
            if(m.gb==i)q.push_back(variants[b][m.vb].block);
        }
    }return assemble(q);
}
#ifndef JOINING_387_RELOCATE_LIBRARY
int main(int argc,char**argv){
    if(argc!=3){cerr<<"usage: relocate WORD OUTPREFIX\n";return 2;}
    string w;ifstream(argv[1])>>w;auto b=runs(w);assert(assemble(b)==w);init(b);
    int n=b.size(),total=0,fixed_improvements=0,flex_improvements=0,flex_over_fixed=0,fixed_best=w.size(),flex_best=w.size();
    for(int sep:{1,2,4,8,16,32,64,128}){
        int count=0;
        for(int a=1;a+sep<n-1;a++){
            int z=a+sep;
            if(b[a].visits.size()!=7&&b[z].visits.size()!=7)continue;
            Case c=remove_pair(a,z,n);
            Move f=price_pair(a,z,c,false),g=price_pair(a,z,c,true);
            assert(f.cost<=c.saved&&g.cost<=f.cost);
            total++;count++;flex_over_fixed+=g.cost<f.cost;
            auto check=[&](const Move&m,int&best,const string&tag) {
                int length=int(w.size())-c.saved+m.cost;
                if(length<best){
                    string s=spell(a,z,c,m);assert(int(s.size())==length);
                    set<string> seen;
                    for(int j=0;j+N<=int(s.size());j++){string p=s.substr(j,N),q=p;sort(q.begin(),q.end());if(q=="0123456")seen.insert(p);}
                    assert(seen.size()==5040);
                    ofstream(string(argv[2])+"."+tag+".txt")<<s<<"\n";best=length;
                    cerr<<tag<<" "<<length<<" removed "<<a<<" "<<z<<" inserted "<<m.ga<<" "<<m.gb<<"\n";
                }
                return length<int(w.size());
            };
            fixed_improvements+=check(f,fixed_best,"fixed");flex_improvements+=check(g,flex_best,"flex");
        }
        cout<<"sep "<<sep<<" cases "<<count<<endl;
    }
    cout<<"total "<<total<<" fixed "<<fixed_best<<" "<<fixed_improvements<<" flex "<<flex_best<<" "<<flex_improvements<<" flex_over_fixed "<<flex_over_fixed<<endl;
}
#endif
