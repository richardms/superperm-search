// small swaps on a plan as joins. usage: mv2lib PLAN TEMPLATES SUMMAX
#define main dm
#include "deep.cpp"
#undef main
int main(int c,char**a){init(a[1],a[2]);int rl;int T=stateT(&rl);build();vector<Mv>A;moves(A,16);int mx=atoi(a[3]);auto st=[&](int s){string t;for(int k=0;k<8;k++)t+=char('0'+S[s][k]);return t;};
 for(auto&m:A){app(m);int t=fastT(m.n,m.sl,m.oa,m.ov);und(m);if(m.dq+t-T>mx)continue;bool b=false;for(int i=0;i<m.n;i++)if(m.oa[i]<0&&0)b=true;if(b)continue;printf("%d %d",m.dq,m.n);for(int i=0;i<m.n;i++)printf(" %s%d%s%d",st(m.oa[i]<0?m.na[i]:m.oa[i]).c_str(),m.oa[i]<0?0:m.ov[i],st(m.na[i]<0?m.oa[i]:m.na[i]).c_str(),m.na[i]<0?0:m.nv[i]);puts("");}}
