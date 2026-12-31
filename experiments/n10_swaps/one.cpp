// effect of every single swap on a plan, by change of Q, change of pieces, walks touched
#define main dm
#include "deep.cpp"
#undef main
int main(int c,char**a){init(a[1],a[2]);int rl;int T=stateT(&rl);build();vector<Mv>A;moves(A,16);map<array<int,5>,int>H;for(auto&m:A){set<int>w;for(int i=0;i<m.n;i++)if(m.oa[i]>=0)w.insert(wk[m.sl[i]]);app(m);int t=fastT(m.n,m.sl,m.oa,m.ov);und(m);H[{m.dq+t-T,m.dq,t-T,m.dr,(int)w.size()}]++;}
 int k=0;for(auto&h:H)if(k++<45)printf("sum %d: dQ %d dT %d rowless %+d walks %d : x%d\n",h.first[0],h.first[1],h.first[2],h.first[3],h.first[4],h.second);}
