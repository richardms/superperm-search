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
//       circle.  Of the 132 - i rows and loops still to come, 97 - i lie outside the seven complete pieces and take
//       at most 1 each.  Every piece takes at most the weight of its support.  So the sum of all weights is at most
//       97 - i plus the seven largest supports that the prefix meets at most once.  The best weights are a linear
//       program.  struct Weights solves it approximately in floating point.  Any weights at all give a valid bound:
//       they are rounded to whole numbers q, Q is the largest sum of q on a circle, and only the whole-number
//       comparison  sum(q) - seven largest supports > (97-i) Q  drops a prefix.
//       The same weights serve the longer prefixes: a further row of weight u uses up Q - u of what is left.
//       Weights are sought from row LF on, where a first look at LK prefixes does not finish the branch, and once
//       more for every complete main.
// (d) to (f) only use that the prefix is part of the main, so they hold for every extension.
//
// usage: open_pairs R:M[,R:M...] THREADS OUTDIR PARTS FIRST LAST [chain.txt]
//   writes OUTDIR/pN.txt for each finished part FIRST <= N < LAST (N numbers the prefixes of ROOTROW rows mod PARTS);
//   parts already there are skipped if they have the expected run and part headers and END, else the program stops.  roots.txt holds the counts of the first ROOTROW rows.
// Build with -O3 -march=native -std=c++20 -pthread -fassociative-math -fno-signed-zeros -fno-trapping-math -fno-math-errno.
//   env MAINS=1 lists the mains that pass (a) to (f), PLAIN=1 switches (d) to (f) off, FROM=row first row of (d), (e).
//   One part that is too large: build with -DROOTS=14 and set SPLIT=N/M.  Only what lies in part N of M of the ordinary
//   build is searched, cut into PARTS pieces by the prefixes of 14 rows.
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
static int plain=0, from=40, listing=0, step=2, most_=24; 
#ifndef ROOTS
#define ROOTS 8
#endif
static const int ROOTROW=ROOTS;
static int first8=0;                                    // prefixes of 8 rows met so far (only with SPLIT)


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
struct Root{ uint16_t p[ROOTROW+1]; uint8_t l[ROOTROW+1]; int top=0; };   // top: number of its first 8 rows
struct Sum{ u64 nodes=0, cut_d=0, cut_e=0, cut_f=0, ends[64]{}, mains[64]{}; };
static inline int pc(__m512i a,__m512i pa,__m512i b,__m512i pb){
#ifdef __AVX512VPOPCNTDQ__
  return int(_mm512_reduce_add_epi64(_mm512_add_epi64(_mm512_popcnt_epi64(_mm512_andnot_si512(pa,a)),_mm512_popcnt_epi64(_mm512_andnot_si512(pb,b)))));
#else
  alignas(64) u64 x[16]; _mm512_store_si512(x,_mm512_andnot_si512(pa,a)); _mm512_store_si512(x+8,_mm512_andnot_si512(pb,b));
  int n=0; for(int i=0;i<12;i++)n+=int(__builtin_popcountll(x[i])); return n;
#endif
}
// weights for (f): maximise the sum of w minus 7 lam, circles at most 1, supports at most lam (primal-dual steps)
struct Weights{
  alignas(64) float w[720],wb[720],wa[720],x[840],y[504],bw[720],ws[720]; float top=0; int K=7; float lam,lamb,lama; int nf,fr[720],V[504],nv; bool open[720];
  float bound(const float*z,float*keep){                 // the bound from any z >= 0, made feasible first
    float M[840],f[720]; for(int k=0;k<840;k++)M[k]=z[circ[k][0]]+z[circ[k][1]]+z[circ[k][2]]+z[circ[k][3]]+z[circ[k][4]]+z[circ[k][5]];
    memset(f,0,sizeof f); float s=0; for(int a=0;a<nf;a++){int c=fr[a];float m=1;for(int j=0;j<7;j++)m=max(m,M[cof[c][j]]);f[c]=z[c]/m;s+=f[c];}
    float t[504]; for(int a=0;a<nv;a++){t[a]=0;for(int k=0;k<30;k++)t[a]+=f[scl[V[a]][k]];} top=0; if(K){ if(nv>K)nth_element(t,t+K,t+nv,greater<float>()); for(int k=0;k<min(K,nv);k++)top+=t[k]; } s-=top; if(keep)memcpy(keep,f,sizeof f); return s; }
  // the exact bound of the weights bw: whole numbers q, Q their largest sum on a circle.  Below 0: no room for `left` rows
  int q[720],Q=1;
  int64_t spare(int left){
    int64_t s=0; Q=1; for(int c=0;c<720;c++){ q[c]=bw[c]>0&&bw[c]<1.01f?int(bw[c]*float(1<<20)):0; s+=q[c]; }
    for(int k=0;k<840;k++){ const uint16_t*c=circ[k]; Q=max(Q,q[c[0]]+q[c[1]]+q[c[2]]+q[c[3]]+q[c[4]]+q[c[5]]); }
    int t[504]; for(int a=0;a<nv;a++){ t[a]=0; for(int k=0;k<30;k++)t[a]+=q[scl[V[a]][k]]; } int n=min(K,nv); if(nv>K&&K)nth_element(t,t+K,t+nv,greater<int>());
    for(int k=0;k<n;k++)s-=t[k]; return int64_t(left)*Q-s; }
  bool warm=false; float Y[504]{}; u64 quick=0, its=0;
  float run(const uint8_t*vis,int*sup_,int n,int iters,float need_,int&used,float eta){ nf=0; nv=n; copy(sup_,sup_+n,V); float B=-99; used=0;
    if(warm){                                             // the weights of the last prefix, filled up where classes have come free
      float M[840]; memcpy(w,bw,sizeof w); for(int c=0;c<720;c++)if(vis[c])w[c]=0; else fr[nf++]=c;
      for(int k=0;k<840;k++)M[k]=w[circ[k][0]]+w[circ[k][1]]+w[circ[k][2]]+w[circ[k][3]]+w[circ[k][4]]+w[circ[k][5]];
      for(int a=0;a<nf;a++){ int c=fr[a]; float m=0; for(int j=0;j<7;j++)m=max(m,M[cof[c][j]]); if(m<.999f){ w[c]+=1-m; for(int j=0;j<7;j++)M[cof[c][j]]+=1-m; } }
      float f[720]; B=bound(w,f); memcpy(bw,f,sizeof f); if(B>need_){ quick++; return B; }
      for(int c=0;c<720;c++)wa[c]=0; memcpy(w,ws,sizeof w); for(int c=0;c<720;c++){ if(vis[c])w[c]=0; else if(w[c]==0)w[c]=f[c]; wb[c]=w[c]; } lamb=lam; for(int a=0;a<nv;a++)y[a]=Y[V[a]];
    } else { for(int c=0;c<720;c++){ w[c]=wb[c]=wa[c]=0; if(!vis[c]){ fr[nf++]=c; w[c]=wb[c]=1.f/6; } } lam=lamb=5; memset(y,0,sizeof y); for(float&q:x)q=.2f; warm=true; }
    int since=0; const float sg=eta,tt=eta; float ysc=.15f; struct Keep{ Weights*p; ~Keep(){ memset(p->Y,0,sizeof p->Y); for(int a=0;a<p->nv;a++)p->Y[p->V[a]]=p->y[a]; memcpy(p->ws,p->w,sizeof p->ws); } } keep{this};
    for(int it=1;it<=iters;it++){
      for(int k=0;k<840;k++){const uint16_t*c=circ[k]; float g=wb[c[0]]+wb[c[1]]+wb[c[2]]+wb[c[3]]+wb[c[4]]+wb[c[5]]-1; x[k]=max(0.f,x[k]+sg*g);} 
      float g[720]; for(int a=0;a<nf;a++){int c=fr[a];float q=1;for(int j=0;j<7;j++)q-=x[cof[c][j]];g[c]=q;}
      float ys=0; for(int a=0;a<nv;a++){float q=-lamb; for(int k=0;k<30;k++)q+=wb[scl[V[a]][k]]; y[a]=max(0.f,y[a]+sg*ysc*q); ys+=y[a]; if(y[a]>0)for(int k=0;k<30;k++)g[scl[V[a]][k]]-=y[a];}
      for(int a=0;a<nf;a++){int c=fr[a];float n2=max(0.f,w[c]+tt*g[c]);wb[c]=2*n2-w[c];w[c]=n2;wa[c]+=n2;}
      {float n2=max(0.f,lam+tt*ysc*(ys-float(K)));lamb=2*n2-lam;lam=n2;} since++;
      if(it%25==0){ float f[720]; float b=bound(w,f); if(b>B){B=b;memcpy(bw,f,sizeof f);} float z[720]; for(int c=0;c<720;c++)z[c]=wa[c]/float(since); b=bound(z,f); if(b>B){B=b;memcpy(bw,f,sizeof f);} used=it; its+=25; if(B>need_)return B; if(it%200==0){memset(wa,0,sizeof wa);since=0;} } }
    return B; }
};
static int LK=300,LG=1,LF=44,LMAIN=1000; static thread_local int LI=300; static float LE=.15f;
struct Walk{ Weights lp; int ww[40][720]; const int*W[MR]{}; int WQ[MR]{}; int64_t bud[MR]{}; int wn[MR]{}, wr[MR]{}; double avg[MR]{}; u64 lps=0,lpk=0,cutb=0,stop=~0ull,tried=0,again=0; bool cut=false;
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
  int nv; int V[504]; u64 adj[128][2];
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
  static u64 low(int n){ return n>=64?~0ull:n<=0?0:(1ull<<n)-1; }
  bool fit(int r,int most){ if(nv>most)return true; graph(r); return seven(low(nv),low(nv-64),7); }    // (e), after space(r)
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
      unsigned m=al&((2u<<__builtin_ctz(v))-1); if(m)rec(J.nx[k],i+1,h,t,m); if(cut)return; }
  }
  u64 filter(int i,int h,u64 t)const{
    t&=OK[i][h]; for(u64 z=t&halfT[i];z;z&=z-1){ int a=__builtin_ctzll(z),A=T[a].r/2; int first=A==i?h:H[A]; if(first>T[a].h-h)t&=~(1ull<<a); } return t; }
  bool keep(int i){                                     // a complete main: is there room?  Weights for this main alone.
    int w0=wn[i],w1=wr[i],li=LI; int64_t b0=bud[i]; const int*p=W[i]; int q0=WQ[i]; LI=LMAIN; bool r=weigh(i); LI=li; wn[i]=w0; wr[i]=w1; bud[i]=b0; W[i]=p; WQ[i]=q0; return r; }
  // new weights for the prefix of i rows: false if they leave no room
  bool weigh(int i){ levels(i); alignas(64) u64 e[8]; _mm512_store_si512(e,tw[i]); nv=0; for(int k=0;k<8;k++){ u64 z=~e[k]; if(k==7)z&=(1ull<<56)-1; for(;z;z&=z-1)V[nv++]=64*k+__builtin_ctzll(z); } if(nv<7)return false;
    int u=0; lps++; lp.run(vis,V,nv,LI,float(97-i)+.01f,u,LE); int64_t sl=lp.spare(97-i); if(sl<0){ lpk++; return false; }
    if(wn[i]==0||double(sl)/lp.Q<double(bud[i])/WQ[i]){ int n=wn[i]; memcpy(ww[n],lp.q,sizeof ww[n]); W[i]=ww[n]; WQ[i]=lp.Q; wn[i]=n+1; wr[i]=i; bud[i]=sl; } return true; }
  void rec(int p,int i,int h,u64 tm,unsigned lengths){
    const uint16_t*R=RC[p]; int marked=0; wp[i]=p; const int*pw=W[i-1]; int64_t gain=0; int summed=0;
    do{ int l=__builtin_ctz(lengths); lengths&=lengths-1; int h2=h+6-l; u64 t=filter(i,h2,tm); if(!t)continue;
      while(marked<l)mark(R[marked++]);
      wl[i]=l; H[i]=h2; if(++o.nodes>stop){ cut=true; break; }
      if(!plain&&i>=LF){ W[i]=pw; WQ[i]=WQ[i-1]; wn[i]=wn[i-1]; wr[i]=wr[i-1]; if(pw){ while(summed<l)gain+=pw[R[summed++]]; bud[i]=bud[i-1]-WQ[i]+gain; if(bud[i]<0){ cutb++; continue; } }
        } if(valid>i-1)valid=i-1;
      u64 e=t&endT[i];
      if(!plain&&(e||(i>=from&&(i-from)%step==0))){         // a prefix that fails takes the longer choices of this row with it
        if(!space(i)){ o.cut_d++; break; }
        if(!fit(i,e?127:most_)){ o.cut_e++; break; }
        }
      if(e){ bool ok=plain||keep(i); for(;e;e&=e-1){ int a=__builtin_ctzll(e); o.ends[a]++; if(ok){ o.mains[a]++; print(a); } } }
      t&=~endT[i]; if(!t)continue;
      if(roots&&i==8)first8++;
      if(roots&&i==ROOTROW){ Root r; r.top=first8-1; for(int k=1;k<=i;k++){ r.p[k]=uint16_t(wp[k]); r.l[k]=uint8_t(wl[k]); } roots->push_back(r); continue; }
      if(!plain&&i>=LF&&wn[i]<39&&(!wn[i]||i-wr[i]>=LG)&&stop==~0ull){      // a short look first; weights only where it does not end
        Sum was=o; size_t len=lines.size(); stop=o.nodes+u64(LK); next(i,h2,t,RQ[p][l-1]); stop=~0ull; tried++;
        if(cut){ cut=false; u64 n=o.nodes; o=was; o.nodes=n; lines.resize(len); again++; if(valid>i-1)valid=i-1; if(weigh(i))next(i,h2,t,RQ[p][l-1]); } }
      else next(i,h2,t,RQ[p][l-1]);
      if(cut)break;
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
static u64 fnv(u64 h,const string&s){ for(unsigned char c:s){ h^=c; h*=1099511628211ull; } return h; }
static string runline;                                  // first line of every file: what the run depends on
static bool done_before(const string&name,const string&receipt){             // true: there and whole.  Anything else that is there stops the program.
  if(!filesystem::exists(name))return false; ifstream f(name,ios::binary); stringstream ss; ss<<f.rdbuf(); string s=ss.str();
  if(s.rfind(runline+receipt,0)!=0||s.size()<4||s.compare(s.size()-4,4,"END\n")!=0){ fprintf(stderr,"%s is damaged or from another run/part\n",name.c_str()); exit(1); } return true; }
static void save(const string&name,const string&s,const string&receipt){
  { ofstream f(name+".tmp",ios::binary); f<<runline<<receipt<<s; f.close(); need(bool(f),"cannot write"); } filesystem::rename(name+".tmp",name); }
int main(int c,char**v){
  need(c>=7,"usage: open_pairs R:M[,R:M...] THREADS OUTDIR PARTS FIRST LAST [chain.txt]");
  auto env=[](const char*n,int d){ const char*s=getenv(n); return s?atoi(s):d; };
  plain=env("PLAIN",0); from=env("FROM",40); listing=env("MAINS",0); LK=env("LK",300); LG=env("LG",1); LF=env("LF",44); LMAIN=env("LMAIN",1000); step=env("STEP",3); most_=env("MOST",16);
  need(plain||LF>ROOTROW,"LF must exceed ROOTS unless PLAIN=1"); // speculative weighted look must not emit roots
  build(); { ifstream f(c>7?v[7]:"chain.txt"); int k=0; while(k<600&&f>>hmin[k])k++; need(k>96,"no chain row"); for(;k<600;k++)hmin[k]=9999; }
  { stringstream ss(v[1]); string t; while(getline(ss,t,',')){ int r=0,m=0; need(sscanf(t.c_str(),"%d:%d",&r,&m)==2&&r>ROOTROW&&r<=96&&6*r-m>=0&&6*r-m<HM,"bad target"); T.push_back({r,6*r-m}); } }
  need(!T.empty()&&T.size()<=64,"1 to 64 targets"); tables();
  int th=atoi(v[2]), parts=atoi(v[4]), first=atoi(v[5]), last=atoi(v[6]); string dir=v[3]; need(th>0&&parts>0&&first>=0&&last<=parts,"bad parts");
  filesystem::create_directories(dir);
  pair<int,int> split{0,0}; if(const char*s=getenv("SPLIT"))need(sscanf(s,"%d/%d",&split.first,&split.second)==2&&split.first>=0&&split.second>split.first&&ROOTROW>=8,"bad SPLIT");
  { u64 h=14695981039346656037ull; string z="open_pairs 6 "+string(v[1])+" parts "+to_string(parts); if(ROOTROW!=8||split.second)z+=" roots "+to_string(ROOTROW)+" split "+to_string(split.first)+"/"+to_string(split.second); for(int k:hmin)z+=" "+to_string(k); for(int k:{plain,from,step,most_,listing,LK,LI,LG,LF,LMAIN})z+=" "+to_string(k);
    char b[64]; snprintf(b,64,"run %016llx\n",(unsigned long long)fnv(h,z)); runline=b; }
  u64 all=T.size()==64?~0ull:(1ull<<T.size())-1; vector<Root> roots;
  { auto w=make_unique<Walk>(); w->roots=&roots; w->rec(0,1,0,all,Walk::allowed(1,0,all)); string name=dir+"/roots.txt", receipt="receipt roots mains "+to_string(bool(listing))+"\n"; if(!done_before(name,receipt))save(name,text(w->o,"roots "+to_string(roots.size())+" parts "+to_string(parts)+"\n"),receipt); }
  if(split.second){ vector<Root> z; for(auto&r:roots)if(r.top%split.second==split.first)z.push_back(r); roots=z; }
  printf("%zu targets, %zu roots of %d rows, parts %d..%d of %d\n",T.size(),roots.size(),ROOTROW,first,last-1,parts); fflush(stdout);
  atomic<int> nx{first}, done{0}; vector<thread> pool; auto t0=chrono::steady_clock::now(); atomic<u64> nodes{0};
  for(int k=0;k<th;k++)pool.emplace_back([&]{ for(;;){ int b=nx++; if(b>=last)break; string name=dir+"/p"+to_string(b)+".txt";
    string receipt="receipt part "+to_string(b)+" mains "+to_string(bool(listing))+"\n"; if(done_before(name,receipt))continue; auto w=make_unique<Walk>();
    for(size_t i=size_t(b);i<roots.size();i+=size_t(parts))w->run(roots[i],all);
    save(name,text(w->o,w->lines),receipt); nodes+=w->o.nodes; done++; if(getenv("TELL"))printf("part %d nodes %.3g lps %.3g killed %.3g cutb %.3g quick %.3g its %.3g looks %.3g again %.3g\n",b,double(w->o.nodes),double(w->lps),double(w->lpk),double(w->cutb),double(w->lp.quick),double(w->lp.its),double(w->tried),double(w->again)); } });
  for(auto&t:pool)t.join();
  double s=chrono::duration<double>(chrono::steady_clock::now()-t0).count();
  printf("finished %d parts, %llu prefixes, %.1f s, %.1f M/s\n",int(done),(unsigned long long)nodes,s,double(nodes)/s/1e6);
  return 0;
}
