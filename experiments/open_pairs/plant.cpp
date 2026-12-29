// plant.cpp: the companion search must find what is planted.  A random closed ring of t rows and LOOPS pure loops hang
// together in a tree; n components share out all other classes at random, each meeting that tree in one class.
// usage: plant T_FROM T_TO COUNT SEED CAP LOOPS
#define main walk_main
#include "open_pairs.cpp"
#undef main
struct B12{ u64 w[12]; };
static B12 Ci[840]; static int sh(const B12&a,const B12&b){int n=0;for(int i=0;i<12;i++)n+=__builtin_popcountll(a.w[i]&b.w[i]);return n;}
#include "ring.hpp"
#include <random>
static mt19937 rg(1); static int T_; static vector<pair<int,int>> P; static uint8_t V[720]; static u64 steps;
static bool grow(int q,int i,int s0,int miss){ if(++steps>3000000)return false; if(i==T_){ for(int k=0;k<5;k++)if(j3[k][q]==s0)return true; return false; }
  int o[5]={0,1,2,3,4}; for(int k=4;k>0;k--)if(rg()%4==0)swap(o[k],o[rg()%unsigned(k+1)]);
  for(int k:o){ int p=j3[k][q],l=0; while(l<6&&!V[RC[p][l]])l++; for(;l>=1&&6-l<=miss;l--){ if(l>3&&rg()%5==0)continue; for(int x=0;x<l;x++)V[RC[p][x]]=1; P.push_back({p,l}); if(grow(RQ[p][l-1],i+1,s0,miss-(6-l)))return true; P.pop_back(); for(int x=0;x<l;x++)V[RC[p][x]]=0; } } return false; }
int main(int c,char**v){ build(); { ifstream f("chain.txt"); int k=0; while(k<600&&f>>hmin[k])k++; need(k>96,"no chain row"); } for(int k=0;k<840;k++)for(int l=0;l<6;l++)Ci[k].w[circ[k][l]>>6]|=1ull<<(circ[k][l]&63); int LB=c>6?atoi(v[6]):0; int found=0,made=0,capped=0,wrong=0; int lo=atoi(v[1]),hi=atoi(v[2]),want=atoi(v[3]); rg.seed(unsigned(atoi(v[4]))); u64 cap=strtoull(v[5],0,10),nodes=0; (void)c; float sl=0;
  for(int tr=0;tr<100000&&made<want;tr++){ T_=lo+int(rg()%unsigned(hi-lo+1)); memset(V,0,720); P.clear(); steps=0; int p=int(rg()%NP); for(int x=0;x<6;x++)V[RC[p][x]]=1; P.push_back({p,6}); if(!grow(RQ[p][5],1,p,T_*8/10+3))continue; made++;
    int n=1+int(rg()%7); B12 U{}; for(int x=0;x<720;x++)if(V[x])U.w[x>>6]|=1ull<<(x&63); int nb=0; for(int z=0;z<4000&&nb<LB;z++){ int k=int(rg()%840); if(sh(Ci[k],U)==1){ for(int i=0;i<12;i++)U.w[i]|=Ci[k].w[i]; nb++; } } if(nb<LB){ made--; continue; }
    // the ring's own part and the loops hang together in a tree; every component touches that tree in one class
    vector<int> on,off; for(int x=0;x<720;x++)((U.w[x>>6]>>(x&63)&1)?on:off).push_back(x); shuffle(on.begin(),on.end(),rg); B12 C[24]{}; for(int k=0;k<n;k++)C[k].w[on[k]>>6]|=1ull<<(on[k]&63); for(int x:off){int k=int(rg()%unsigned(n)); C[k].w[x>>6]|=1ull<<(x&63);}
    // weights as in finish.cpp
    float w[720],M[840]; for(int x=0;x<720;x++){ w[x]=1.f/6; for(int k=0;k<n;k++)if(C[k].w[x>>6]>>(x&63)&1)w[x]=0; } for(int it=0;it<60;it++){ for(int k=0;k<840;k++){M[k]=0;for(int l=0;l<6;l++)M[k]+=w[circ[k][l]];} for(int x=0;x<720;x++)if(w[x]>0){float m=0;for(int j=0;j<7;j++)m=max(m,M[cof[x][j]]);w[x]/=m;} }
    int qw[720],Q=1; for(int x=0;x<720;x++)qw[x]=int(w[x]*float(1<<20)); for(int k=0;k<840;k++){ int u=0; for(int l=0;l<6;l++)u+=qw[circ[k][l]]; Q=max(Q,u); }
    Ring o; bool ok=o.run(C,n,T_,LB,qw,Q,cap); nodes+=o.rows; sl+=float(o.slack)/float(Q);
    if(ok){ found++; int m=n; B12 r{}; for(auto[a,l]:o.path)for(int x=0;x<l;x++){int y=RC[a][x]; if(r.w[y>>6]>>(y&63)&1)wrong++; r.w[y>>6]|=1ull<<(y&63);} if(!Ring::join(C,m,r))wrong++; for(int k:o.lps)if(!Ring::join(C,m,Ci[k]))wrong++; int all=0; for(int i=0;i<12;i++)all+=__builtin_popcountll(C[0].w[i]); wrong+=m!=1||all!=720||int(o.path.size())!=T_||int(o.lps.size())!=LB;
      for(size_t z=0;z<o.path.size();z++){auto[a,l]=o.path[z];int b=o.path[(z+1)%o.path.size()].first,q=RQ[a][l-1];bool g=false;for(int k=0;k<5;k++)g|=j3[k][q]==b;wrong+=!g;} }
    else if(o.over)capped++; else {printf("MISSED t %d n %d slack %.2f\n",T_,n,double(o.slack)/Q);} }
  printf("rings %d found %d capped %d wrong %d nodes %llu mean slack %.2f\n",made,found,capped,wrong,(unsigned long long)nodes,sl/float(made)); }
