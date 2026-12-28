// open_pairs.cpp  -  every main path of the mixed family at 5,904 that reaches chosen pairs (rows, marks).
//
// Definitions as in README.md and short_companions.c.  No companion is fixed.  By relabelling the first mark is
// 1234567.  Joins between rows have shift three (Stage 8, ordinary main).  A prefix of i rows is dropped when
//   (a) a rotation class repeats;
//   (b) no target is left within reach: the rows still to come have at least hmin[] holes (published chain row);
//   (c) the direction rule fails: reading a main backwards gives a main, so list only those whose first
//       floor(r/2) rows have at most as many holes as their last floor(r/2) rows (ties are kept twice);
//   (d) the complete supports that meet the prefix at most once cover fewer than 203 classes outside it
//       (prefix_space.md);
//   (e) no seven of those supports fit together: two that share two classes, or that share a class off the prefix
//       and both meet the prefix, close a cycle;
//   (f) the space left is too small: weights >= 0 on the classes off the prefix, at most 1 on every insertion
//       circle.  The 132 - i rows and loops still to come take at most 1 each.  A complete piece of five rows
//       brings only 29 classes of its own (all but its parent), so it wastes 5 minus those weights.  Seven supports
//       that fit together as in (e) must waste no more than what is left.
// (d) to (f) only use that the prefix is part of the main, so they hold for every extension.
//
// usage: open_pairs R:M[,R:M...] THREADS OUTDIR PARTS FIRST LAST [chain.txt]
//   writes OUTDIR/pN.txt for each finished part FIRST <= N < LAST (N numbers the prefixes of ROOTROW rows mod PARTS);
//   parts already there are skipped.  roots.txt holds the counts of the first ROOTROW rows.
//   env MAINS=1 lists the mains that pass (a) to (f), PLAIN=1 switches (d) to (f) off, FROM=row first row of (d), (e),
//   LPFROM=row, LPSTEP=n for (f).
#include <immintrin.h>
#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <map>
#include <memory>
#include <mutex>
#include <sstream>
#include <string>
#include <thread>
#include <vector>
using namespace std;
typedef uint64_t u64;
static const int NP=5040, MR=112, HM=80;
static void need(bool b,const char*m){ if(!b){ fprintf(stderr,"%s\n",m); exit(1); } }
static int perm_[NP][7];
static uint16_t cls[NP], rs[NP], j3[5][NP], RC[NP][6], RQ[NP][6];
static const char*jname[5]={"321","312","231","213","132"};
struct alignas(64) V8{ u64 w[8]; };
struct alignas(64) V16{ u64 w[16]; };
struct alignas(64) Next{ uint16_t nx[5], rc[5][6]; };
static V8 mem[720]; static V16 sup[504]; static Next NX[NP];
static uint16_t circ[840][6], circq[840][6], cof[720][7], scl[504][30];
static u64 far_[504][8], one_[504][8]; static int16_t meet[504][504];
static int hmin[600];
struct Target{ int r,h; }; static vector<Target> T;
static u64 OK[MR][HM], endT[MR], halfT[MR];
static int plain=0, from=40, lpfrom=99, lpstep=2, listing=0, step=2, most_=24; static const int ROOTROW=8;

static void build(){
  map<array<int,7>,int> ix; int p[7]={0,1,2,3,4,5,6}, n=0;
  do{ array<int,7>a; copy(p,p+7,a.begin()); ix[a]=n; copy(p,p+7,perm_[n]); n++; }while(next_permutation(p,p+7));
  static const int c[5][3]={{2,1,0},{2,0,1},{1,2,0},{1,0,2},{0,2,1}};
  for(int q=0;q<NP;q++){ const int*a=perm_[q]; int z=int(find(a,a+7,0)-a); array<int,7>b; for(int i=0;i<7;i++)b[i]=a[(z+i)%7];
    cls[q]=uint16_t(ix.at(b)); rs[q]=uint16_t(ix.at({a[0],a[2],a[3],a[4],a[5],a[6],a[1]}));
    for(int k=0;k<5;k++) j3[k][q]=uint16_t(ix.at({a[c[k][2]],a[3],a[4],a[5],a[6],a[c[k][0]],a[c[k][1]]})); }
  map<array<int,5>,int> sm; int ns[504]{};
  for(int x=0;x<720;x++)for(int y=0;y<7;y++)for(int z=y+1;z<7;z++){ array<int,5>e; int m=0;
    for(int i=0;i<7;i++)if(perm_[x][i]!=y&&perm_[x][i]!=z)e[m++]=perm_[x][i];
    rotate(e.begin(),min_element(e.begin(),e.end()),e.end());
    int s=sm.emplace(e,int(sm.size())).first->second; need(s<504&&ns[s]<30,"supports"); scl[s][ns[s]++]=uint16_t(x);
    sup[s].w[x>>6]|=1ull<<(x&63); mem[x].w[s>>6]|=1ull<<(s&63); }
  need(sm.size()==504,"supports");
  for(int q=0;q<NP;q++){ int m=q; for(int l=0;l<6;l++){ RC[q][l]=cls[m]; RQ[q][l]=uint16_t(m); m=rs[m]; } need(m==q,"row"); }
  for(int q=0;q<NP;q++)for(int k=0;k<5;k++){ NX[q].nx[k]=j3[k][q]; memcpy(NX[q].rc[k],RC[j3[k][q]],12); }
  vector<char> d(NP); int nc=0, k7[720]{};
  for(int q=0;q<NP;q++)if(!d[q]){ need(nc<840,"circles"); for(int l=0;l<6;l++){ d[RQ[q][l]]=1; int x=RC[q][l]; circ[nc][l]=uint16_t(x); circq[nc][l]=RQ[q][l]; need(k7[x]<7,"circles"); cof[x][k7[x]++]=uint16_t(nc); } nc++; }
  need(nc==840,"circles");
  for(int a=0;a<504;a++)for(int b=0;b<504;b++)if(a!=b){ int m=0,x=-1;
    for(int i=0;i<12;i++){ u64 z=sup[a].w[i]&sup[b].w[i]; m+=__builtin_popcountll(z); if(z)x=i*64+__builtin_ctzll(z); }
    if(m==0)far_[a][b>>6]|=1ull<<(b&63); if(m==1){ one_[a][b>>6]|=1ull<<(b&63); meet[a][b]=int16_t(x); } }
}
static void tables(){
  for(size_t t=0;t<T.size();t++){ auto g=T[t]; int A=g.r/2; endT[g.r]|=1ull<<t; halfT[g.r-A]|=1ull<<t;
    for(int i=0;i<=g.r;i++)for(int h=0;h<HM;h++){ int left=g.h-h;
      if(left<hmin[g.r-i]||left>5*(g.r-i))continue;
      if(i<=A&&2*(h+hmin[A-i])>g.h)continue;             // first half <= last half, and together at most h
      OK[i][h]|=1ull<<t; } }
}
struct Root{ uint16_t p[ROOTROW+1]; uint8_t l[ROOTROW+1]; };
struct Sum{ u64 nodes=0, cut_d=0, cut_e=0, cut_f=0, ends[64]{}, mains[64]{}; };
static inline int pc(__m512i a,__m512i pa,__m512i b,__m512i pb){
#ifdef __AVX512VPOPCNTDQ__
  return int(_mm512_reduce_add_epi64(_mm512_add_epi64(_mm512_popcnt_epi64(_mm512_andnot_si512(pa,a)),_mm512_popcnt_epi64(_mm512_andnot_si512(pb,b)))));
#else
  alignas(64) u64 x[16]; _mm512_store_si512(x,_mm512_andnot_si512(pa,a)); _mm512_store_si512(x+8,_mm512_andnot_si512(pb,b));
  int n=0; for(int i=0;i<12;i++)n+=int(__builtin_popcountll(x[i])); return n;
#endif
}
struct Walk{
  alignas(64) uint8_t vis[720+48]{}; alignas(64) u64 pres[16]{}; __m512i sn[MR], tw[MR];
  int wl[MR]{}, wp[MR]{}, H[MR]{}, valid=0; Sum o; vector<Root>*roots=nullptr; string lines; bool far=false;
  Walk(){ sn[0]=tw[0]=_mm512_setzero_si512(); }
  void mark(int c){ vis[c]=1; pres[c>>6]|=1ull<<(c&63); }
  void unmark(int c){ vis[c]=0; pres[c>>6]&=~(1ull<<(c&63)); }
  void levels(int r){                                   // supports met once / twice by rows 1..i.  Row r may still grow, so it is not kept.
    for(int i=valid+1;i<=r;i++){ __m512i s=sn[i-1], t=tw[i-1]; const uint16_t*R=RC[wp[i]];
      for(int l=0;l<wl[i];l++){ __m512i m=_mm512_load_si512(&mem[R[l]]); t=_mm512_or_si512(t,_mm512_and_si512(s,m)); s=_mm512_or_si512(s,m); }
      sn[i]=s; tw[i]=t; }
    valid=r-1;
  }
  int nv; int V[504]; u64 adj[128][2]; float L[128];
  bool space(int r){                                    // (d)
    levels(r); alignas(64) u64 e[8]; _mm512_store_si512(e,tw[r]);
    __m512i a=_mm512_setzero_si512(), b=a, pa=_mm512_load_si512(pres), pb=_mm512_load_si512(pres+8); int k=0; nv=0; far=false;
    for(int i=0;i<8;i++){ u64 z=~e[i]; if(i==7)z&=(1ull<<56)-1;
      for(;z;z&=z-1){ int x=64*i+__builtin_ctzll(z); V[nv++]=x; const V16&s=sup[x];
        a=_mm512_or_si512(a,_mm512_load_si512(s.w)); b=_mm512_or_si512(b,_mm512_load_si512(s.w+8));
        if((++k&7)==0&&pc(a,pa,b,pb)>=203){            // enough.  The rest only matters for (e) and (f).
          for(z&=z-1;;){ for(;z;z&=z-1)V[nv++]=64*i+__builtin_ctzll(z); if(++i>7)break; z=~e[i]; if(i==7)z&=(1ull<<56)-1; }
          return true; } } }
    return k>=7&&pc(a,pa,b,pb)>=203;
  }
  void graph(int r){                                    // which of V[0..nv) fit together two at a time
    alignas(64) u64 q[8]; _mm512_store_si512(q,sn[r]);
    for(int a=0;a<nv;a++)adj[a][0]=adj[a][1]=0;
    for(int a=0;a<nv;a++){ int x=V[a]; bool hx=q[x>>6]>>(x&63)&1;
      for(int b=0;b<a;b++){ int y=V[b]; bool ok=far_[x][y>>6]>>(y&63)&1;
        if(!ok&&(one_[x][y>>6]>>(y&63)&1)) ok=!(hx&&(q[y>>6]>>(y&63)&1))||vis[meet[x][y]];
        if(ok){ adj[a][b>>6]|=1ull<<(b&63); adj[b][a>>6]|=1ull<<(a&63); } } }
  }
  bool seven(u64 a0,u64 a1,int k){
    int n=__builtin_popcountll(a0)+__builtin_popcountll(a1); if(n<k)return false; if(k==1)return true;
    for(;n>=k;n--){ int i; if(a0){ i=__builtin_ctzll(a0); a0&=a0-1; } else { i=64+__builtin_ctzll(a1); a1&=a1-1; }
      if(seven(a0&adj[i][0],a1&adj[i][1],k-1))return true; }
    return false;
  }
  bool cheap(u64 a0,u64 a1,int k,float left){           // the same with total waste at most left; V in order of waste
    int n=__builtin_popcountll(a0)+__builtin_popcountll(a1);
    for(;n>=k;n--){ int i; if(a0){ i=__builtin_ctzll(a0); a0&=a0-1; } else { i=64+__builtin_ctzll(a1); a1&=a1-1; }
      if(L[i]*k>left)return false; if(k==1)return true;
      if(cheap(a0&adj[i][0],a1&adj[i][1],k-1,left-L[i]))return true; }
    return false;
  }
  static u64 low(int n){ return n>=64?~0ull:n<=0?0:(1ull<<n)-1; }
  bool fit(int r,int most){ if(nv>most)return true; graph(r); return seven(low(nv),low(nv-64),7); }    // (e), after space(r)
  bool room(int i,int rounds){                          // (f), after space(i).  Any weights are valid; `rounds` improves them.
    float w[720]; int fr[720], nf=0; uint8_t cn[840]; float M[840];
    for(int c=0;c<720;c++)if(!vis[c])fr[nf++]=c; else w[c]=0;
    for(int k=0;k<840;k++){ int n=0; for(int l=0;l<6;l++)n+=!vis[circ[k][l]]; cn[k]=uint8_t(n); }
    float S=0; for(int a=0;a<nf;a++){ int c=fr[a],m=1; for(int j=0;j<7;j++)m=max<int>(m,cn[cof[c][j]]); w[c]=1.f/float(m); S+=w[c]; }
    const float eps=2e-3f; float left=float(132-i)-S+eps; if(left<0)return false;
    if(rounds<20&&left>4.6f)return true;                 // too far away to be worth the rounds
    for(int it=0;it<rounds;it++){
      for(int k=0;k<840;k++){ const uint16_t*c=circ[k]; M[k]=w[c[0]]+w[c[1]]+w[c[2]]+w[c[3]]+w[c[4]]+w[c[5]]; }
      S=0; for(int a=0;a<nf;a++){ int c=fr[a]; const uint16_t*f=cof[c]; float m=max(max(max(M[f[0]],M[f[1]]),max(M[f[2]],M[f[3]])),max(max(M[f[4]],M[f[5]]),M[f[6]])); w[c]/=m; S+=w[c]; } }
    left=float(132-i)-S+eps; if(left<0)return false;
    pair<float,int> c[504]; int n=0;
    for(int a=0;a<nv;a++){ int x=V[a]; float t=0,mn=9; for(int k=0;k<30;k++){ float y=w[scl[x][k]]; t+=y; mn=min(mn,y); }
      float z=max(0.f,5-(t-mn)-1e-4f); if(z<=left)c[n++]={z,x}; }   // a support on the path has its parent there, of weight 0
    if(n<7)return false; sort(c,c+n); float z=0; for(int k=0;k<7;k++)z+=c[k].first; if(z>left)return false;
    if(n>127)return true;
    nv=n; for(int a=0;a<n;a++){ V[a]=c[a].second; L[a]=c[a].first; }
    graph(i); return cheap(low(nv),low(nv-64),7,left);
  }
  void print(int t){
    if(!listing)return; char b[16]; snprintf(b,16,"%d:%d ",T[t].r,6*T[t].r-T[t].h); lines+=b;
    for(int i=1;i<=T[t].r;i++){ lines+=char('0'+wl[i]); if(i<T[t].r){ int q=RQ[wp[i]][wl[i]-1]; for(int k=1;k<5;k++)if(j3[k][q]==wp[i+1]){ lines+='['; lines+=jname[k]; lines+=']'; } } }
    lines+='\n';
  }
  static unsigned allowed(int i,int h,u64 t){ unsigned m=0; for(int l=1;l<=6;l++)if(h+6-l<HM&&(OK[i][h+6-l]&t))m|=1u<<l; return m; }
  void next(int i,int h,u64 t,int q){
    unsigned al=allowed(i+1,h,t); if(!al)return; const Next&J=NX[q];
    for(int k=0;k<5;k++){ const uint16_t*r=J.rc[k];
      unsigned v=vis[r[0]]|vis[r[1]]<<1|vis[r[2]]<<2|vis[r[3]]<<3|vis[r[4]]<<4|vis[r[5]]<<5|64u;
      unsigned m=al&((2u<<__builtin_ctz(v))-1); if(m)rec(J.nx[k],i+1,h,t,m); }
  }
  u64 filter(int i,int h,u64 t)const{
    t&=OK[i][h]; for(u64 z=t&halfT[i];z;z&=z-1){ int a=__builtin_ctzll(z),A=T[a].r/2; int first=A==i?h:H[A]; if(first>T[a].h-h)t&=~(1ull<<a); } return t; }
  void rec(int p,int i,int h,u64 tm,unsigned lengths){
    const uint16_t*R=RC[p]; int marked=0; wp[i]=p;
    do{ int l=__builtin_ctz(lengths); lengths&=lengths-1; int h2=h+6-l; u64 t=filter(i,h2,tm); if(!t)continue;
      while(marked<l)mark(R[marked++]);
      wl[i]=l; H[i]=h2; o.nodes++; if(valid>i-1)valid=i-1;
      u64 e=t&endT[i];
      if(!plain&&(e||(i>=from&&(i-from)%step==0))){         // a prefix that fails takes the longer choices of this row with it
        if(!space(i)){ o.cut_d++; break; }
        if(!fit(i,e?127:most_)){ o.cut_e++; break; }
        if(i>=lpfrom&&(i-lpfrom)%lpstep==0&&!room(i,10)){ o.cut_f++; break; } }
      if(e){ bool ok=plain||(space(i),room(i,60)); for(;e;e&=e-1){ int a=__builtin_ctzll(e); o.ends[a]++; if(ok){ o.mains[a]++; print(a); } } }
      t&=~endT[i]; if(!t)continue;
      if(roots&&i==ROOTROW){ Root r; for(int k=1;k<=i;k++){ r.p[k]=uint16_t(wp[k]); r.l[k]=uint8_t(wl[k]); } roots->push_back(r); continue; }
      next(i,h2,t,RQ[p][l-1]);
      if(valid>i-1)valid=i-1;
    }while(lengths);
    while(marked)unmark(R[--marked]);
  }
  void run(const Root&r,u64 all){
    int h=0; u64 t=all; valid=0;
    for(int i=1;i<=ROOTROW;i++){ wp[i]=r.p[i]; wl[i]=r.l[i]; h+=6-wl[i]; H[i]=h; for(int l=0;l<wl[i];l++)mark(RC[wp[i]][l]); t=filter(i,h,t)&~endT[i]; }
    next(ROOTROW,h,t,RQ[wp[ROOTROW]][wl[ROOTROW]-1]);
    for(int i=1;i<=ROOTROW;i++)for(int l=0;l<wl[i];l++)unmark(RC[wp[i]][l]);
  }
};
static string text(const Sum&s,const string&lines){
  ostringstream f; f<<"prefixes "<<s.nodes<<" cut "<<s.cut_d<<" "<<s.cut_e<<" "<<s.cut_f<<"\n";
  for(size_t t=0;t<T.size();t++)f<<"target "<<T[t].r<<":"<<6*T[t].r-T[t].h<<" ends "<<s.ends[t]<<" mains "<<s.mains[t]<<"\n";
  f<<lines<<"END\n"; return f.str(); }
static void save(const string&name,const string&s){
  { ofstream f(name+".tmp",ios::binary); f<<s; f.close(); need(bool(f),"cannot write"); } filesystem::rename(name+".tmp",name); }
int main(int c,char**v){
  need(c>=7,"usage: open_pairs R:M[,R:M...] THREADS OUTDIR PARTS FIRST LAST [chain.txt]");
  auto env=[](const char*n,int d){ const char*s=getenv(n); return s?atoi(s):d; };
  plain=env("PLAIN",0); from=env("FROM",40); lpfrom=env("LPFROM",99); lpstep=env("LPSTEP",2); listing=env("MAINS",0); step=env("STEP",2); most_=env("MOST",24);
  build(); { ifstream f(c>7?v[7]:"chain.txt"); int k=0; while(k<600&&f>>hmin[k])k++; need(k>96,"no chain row"); for(;k<600;k++)hmin[k]=9999; }
  { stringstream ss(v[1]); string t; while(getline(ss,t,',')){ int r=0,m=0; need(sscanf(t.c_str(),"%d:%d",&r,&m)==2&&r>ROOTROW&&r<=96&&6*r-m>=0&&6*r-m<HM,"bad target"); T.push_back({r,6*r-m}); } }
  need(!T.empty()&&T.size()<=64,"1 to 64 targets"); tables();
  int th=atoi(v[2]), parts=atoi(v[4]), first=atoi(v[5]), last=atoi(v[6]); string dir=v[3]; need(th>0&&parts>0&&first>=0&&last<=parts,"bad parts");
  filesystem::create_directories(dir);
  u64 all=T.size()==64?~0ull:(1ull<<T.size())-1; vector<Root> roots;
  { auto w=make_unique<Walk>(); w->roots=&roots; w->rec(0,1,0,all,Walk::allowed(1,0,all)); save(dir+"/roots.txt",text(w->o,"roots "+to_string(roots.size())+" parts "+to_string(parts)+"\n")); }
  printf("%zu targets, %zu roots of %d rows, parts %d..%d of %d\n",T.size(),roots.size(),ROOTROW,first,last-1,parts); fflush(stdout);
  atomic<int> nx{first}, done{0}; vector<thread> pool; auto t0=chrono::steady_clock::now(); atomic<u64> nodes{0};
  for(int k=0;k<th;k++)pool.emplace_back([&]{ for(;;){ int b=nx++; if(b>=last)break; string name=dir+"/p"+to_string(b)+".txt";
    if(filesystem::exists(name))continue; auto w=make_unique<Walk>();
    for(size_t i=size_t(b);i<roots.size();i+=size_t(parts))w->run(roots[i],all);
    save(name,text(w->o,w->lines)); nodes+=w->o.nodes; done++; } });
  for(auto&t:pool)t.join();
  double s=chrono::duration<double>(chrono::steady_clock::now()-t0).count();
  printf("finished %d parts, %llu prefixes, %.1f s, %.1f M/s\n",int(done),(unsigned long long)nodes,s,double(nodes)/s/1e6);
  return 0;
}
