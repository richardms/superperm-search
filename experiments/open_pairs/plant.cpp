// plant.cpp: the companion search must find a planted ring.  A random closed ring of t rows; `n` of its classes become
// the meeting points of n components that share out all classes off the ring at random.
#define main walk_main
#include "open_pairs.cpp"
#undef main
struct B12{ u64 w[12]; };
#include "ring.hpp"
#include <random>
static mt19937 rg(1); static int T_; static vector<pair<int,int>> P; static uint8_t V[720]; static u64 steps;
static bool grow(int q,int i,int s0,int miss){ if(++steps>20000000)return false; if(i==T_){ for(int k=0;k<5;k++)if(j3[k][q]==s0)return true; return false; }
  int o[5]={0,1,2,3,4}; for(int k=4;k>0;k--)if(rg()%4==0)swap(o[k],o[rg()%unsigned(k+1)]);
  for(int k:o){ int p=j3[k][q],l=0; while(l<6&&!V[RC[p][l]])l++; for(;l>=1&&6-l<=miss;l--){ if(l>3&&rg()%5==0)continue; for(int x=0;x<l;x++)V[RC[p][x]]=1; P.push_back({p,l}); if(grow(RQ[p][l-1],i+1,s0,miss-(6-l)))return true; P.pop_back(); for(int x=0;x<l;x++)V[RC[p][x]]=0; } } return false; }
int main(int c,char**v){ build(); int found=0,made=0,capped=0,wrong=0; int lo=atoi(v[1]),hi=atoi(v[2]),want=atoi(v[3]); rg.seed(unsigned(atoi(v[4]))); u64 cap=strtoull(v[5],0,10),nodes=0; (void)c; float sl=0;
  for(int tr=0;tr<100000&&made<want;tr++){ T_=lo+int(rg()%unsigned(hi-lo+1)); memset(V,0,720); P.clear(); steps=0; int p=int(rg()%NP); for(int x=0;x<6;x++)V[RC[p][x]]=1; P.push_back({p,6}); if(!grow(RQ[p][5],1,p,T_*8/10+3))continue; made++;
    int n=1+int(rg()%7); vector<int> on,off; for(int x=0;x<720;x++)(V[x]?on:off).push_back(x); shuffle(on.begin(),on.end(),rg); B12 C[16]{}; for(int k=0;k<n;k++)C[k].w[on[k]>>6]|=1ull<<(on[k]&63); for(int x:off){int k=int(rg()%unsigned(n)); C[k].w[x>>6]|=1ull<<(x&63);}
    Comp o; o.cap=cap; float w0[720]; for(float&z:w0)z=1.f/6; bool ok=o.run(C,n,T_,w0,300); nodes+=o.nodes; sl+=o.left0;
    if(ok){ found++; uint8_t s[720]{}; int cc[16]{},m=0; for(auto[a,l]:o.path)for(int x=0;x<l;x++){int y=RC[a][x]; if(s[y]++)wrong++; m++; if(o.g[y]>=0&&cc[o.g[y]]++)wrong++; } if(m!=o.len||int(o.path.size())!=T_)wrong++; for(size_t z=0;z<o.path.size();z++){auto[a,l]=o.path[z];int b=o.path[(z+1)%o.path.size()].first,q=RQ[a][l-1];bool g=false;for(int k=0;k<5;k++)g|=j3[k][q]==b;wrong+=!g;} }
    else if(o.over)capped++; else {printf("MISSED t %d n %d slack %.2f\n",T_,n,o.left0);} }
  printf("rings %d found %d capped %d wrong %d nodes %llu mean slack %.2f\n",made,found,capped,wrong,(unsigned long long)nodes,sl/float(made)); }
