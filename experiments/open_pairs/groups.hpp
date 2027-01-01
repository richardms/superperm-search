// groups.hpp: one set of weights for many sets of seven complete supports.
//
// A node: some supports are placed, `components` are what they and the main have become, K supports are still to come, and with b pure
// loops and one closed companion of t rows everything must become one tree that covers the 720 classes.  Missing classes: those in no
// component.  Weights: w on the missing classes, one value for every component, u on the 840 join blocks (6 ends and 6 starts each),
// h >= 0 on every end-start pair of one class in a block.
//
// For a complete set T the pieces still to come (companion and loops) meet the items (missing classes and components of T) exactly
// items + b times, because piece and item meetings form a tree.  Consecutive rows share a block, so the u cancel round the companion; a row
// may not start in the class where the last one ended, so starts(p) + ends(pair of p) <= rows through the block, which pays for h.  With
//   Q = max over the rows allowed of  w(row) + u(end block) - u(start block) + H(start block) - h(start) - h(end),   L = max loop,
//   f(T) = w of the classes that T leaves + for every component of T the least w on it,    m = min(0, least w):
// a finish of T needs  f(T) + m b <= t Q + b L.  The difference is the room of T.  Any values give a valid test; the solver (a primal-dual
// method on floats) only proposes them, `sweep` rounds them to whole numbers and decides.  A row or loop that alone wastes more than the
// largest room of the sets left is taken out for good.
struct ChainTab{ alignas(64) int rc[6][5056], ou[6][5056], in_[5056]; int out[NP]; alignas(64) int pe[6][5056]; int pend[NP], ip[840][6];
  void build(){ fill_n(out,NP,-1); fill_n(in_,5056,-1); int nb=0; for(int q=0;q<NP;q++)if(out[q]<0){ int b=nb++; vector<int> a{q}; out[q]=b; for(size_t i=0;i<a.size();i++)for(int j=0;j<5;j++){ int p=j3[j][a[i]]; if(in_[p]>=0){ need(in_[p]==b,"block"); continue; } in_[p]=b; for(int z=0;z<NP;z++)for(int k=0;k<5;k++)if(j3[k][z]==p&&out[z]<0){ out[z]=b; a.push_back(z); } } }
    need(nb==840,"840 blocks"); int ni[840]{}; for(int p=0;p<NP;p++){ ip[in_[p]][ni[in_[p]]++]=p; for(int l=0;l<6;l++){ rc[l][p]=RC[p][l]; ou[l][p]=out[RQ[p][l]]; } }
    fill_n(pend,NP,-1); for(int q=0;q<NP;q++)for(int j=0;j<6;j++){ int p=ip[out[q]][j]; if(cls[p]==cls[q]){ need(pend[q]<0,"pair"); pend[q]=p; } } for(int q=0;q<NP;q++)need(pend[q]>=0,"pair");
    for(int p=0;p<NP;p++)for(int l=0;l<6;l++)pe[l][p]=pend[RQ[p][l]];
    for(int p=NP;p<5056;p++){ in_[p]=0; for(int l=0;l<6;l++){ rc[l][p]=ou[l][p]=0; pe[l][p]=NP; } } } };
static ChainTab ct;

struct Chain{                                             // rows allowed and the two products with the matrix of rows
  static const int N=5056; typedef float X[6][N];
  alignas(64) X x,xa,ax,ax2,lim; alignas(64) float w[736],w2[736],wa[736],u[856],u2[856],ua[856],gw[736],gu[856],h[N],h2[N],ha[N],gh[N]; int8_t g[720]; int n=0,size[24]; u64 its=0; float om=1; static constexpr float HS=.3f;
  // only start marks with a usable row are kept: np of them, pl their numbers, and the tables in that order.  lim: 1 allowed, more: not
  int np=0,npv=0; alignas(64) int pl[N],in_[N]; alignas(64) int rc[6][N],ou[6][N],pe[6][N]; vector<int> LP_; int b=0,t=0; float lamL=0; alignas(64) float z[848],lv[848];
  void compact(const float(*full)[N]){ np=0; for(int p=0;p<NP;p++){ bool a=false; for(int l=0;l<6;l++)a|=full[l][p]<2; if(!a)continue; pl[np]=p; in_[np]=ct.in_[p]; for(int l=0;l<6;l++){ rc[l][np]=ct.rc[l][p]; ou[l][np]=ct.ou[l][p]; pe[l][np]=ct.pe[l][p]; lim[l][np]=full[l][p]; } np++; }
    npv=(np+15)&~15; for(int i=np;i<npv;i++){ pl[i]=NP; in_[i]=0; for(int l=0;l<6;l++){ rc[l][i]=ou[l][i]=0; pe[l][i]=NP; lim[l][i]=2e9f; } } }
  void A(const float*w,const float*u,const float*h,X v)const{ alignas(64) float ub[848]; for(int b=0;b<840;b++){ float H=0; for(int j=0;j<6;j++)H+=h[ct.ip[b][j]]; ub[b]=H-u[b]; }
    for(int p=0;p<npv;p+=16){ __m512 s=_mm512_sub_ps(_mm512_i32gather_ps(_mm512_load_si512(in_+p),ub,4),_mm512_i32gather_ps(_mm512_load_si512(pl+p),h,4)); for(int l=0;l<6;l++){ s=_mm512_add_ps(s,_mm512_i32gather_ps(_mm512_load_si512(rc[l]+p),w,4)); _mm512_store_ps(v[l]+p,_mm512_sub_ps(_mm512_add_ps(s,_mm512_i32gather_ps(_mm512_load_si512(ou[l]+p),u,4)),_mm512_i32gather_ps(_mm512_load_si512(pe[l]+p),h,4))); } } }
  void At(const X x,float*gw,float*gu,float*gh)const{ alignas(64) float se[N]; alignas(64) float F[848]; memset(se,0,sizeof se); memset(F,0,sizeof F); memset(gw,0,736*4); memset(gu,0,856*4); const __m512 zz=_mm512_setzero_ps(); alignas(64) float t_[16];
    for(int p=0;p<npv;p+=16){ __m512 t=zz; for(int l=5;l>=0;l--){ __m512 y=_mm512_load_ps(x[l]+p); unsigned k=_mm512_cmp_ps_mask(y,zz,_CMP_GT_OQ); for(;k;k&=k-1){ int i=p+__builtin_ctz(k); float a=x[l][i]; gu[ou[l][i]]+=a; se[pe[l][i]]+=a; }
        t=_mm512_add_ps(t,y); k=_mm512_cmp_ps_mask(t,zz,_CMP_GT_OQ); if(k){ _mm512_store_ps(t_,t); for(;k;k&=k-1){ int i=__builtin_ctz(k); gw[rc[l][p+i]]+=t_[i]; if(!l){ F[in_[p+i]]+=t_[i]; se[pl[p+i]]+=t_[i]; } } } } }
    for(int b=0;b<840;b++)gu[b]-=F[b]; for(int p=0;p<N;p+=16)_mm512_store_ps(gh+p,_mm512_sub_ps(_mm512_i32gather_ps(_mm512_load_si512(ct.in_+p),F,4),_mm512_load_ps(se+p))); for(int p=NP;p<N;p++)gh[p]=0; }
  X fl;
  void setup(const B12*C,int nc){ n=nc; memset(g,-1,sizeof g); for(int k=0;k<n;k++){ size[k]=0; for(int i=0;i<12;i++)for(u64 z=C[k].w[i];z;z&=z-1){ g[i*64+__builtin_ctzll(z)]=int8_t(k); size[k]++; } }
    for(int p=0;p<N;p++){ int s=0; bool bad=p>=NP; for(int l=0;l<6;l++){ if(!bad){ int c=RC[p][l]; if(g[c]>=0){ if(s>>g[c]&1)bad=true; s|=1<<g[c]; } } fl[l][p]=bad?2e9f:1.f; } } }
  void tie(float*z){ float s[24]{}; for(int c=0;c<720;c++)if(g[c]>=0)s[g[c]]+=z[c]; for(int c=0;c<720;c++)if(g[c]>=0)z[c]=s[g[c]]; }      // gradient of a component: the sum over its classes

  float lo(const float*w,int k)const{ const uint16_t*c=circ[k]; return w[c[0]]+w[c[1]]+w[c[2]]+w[c[3]]+w[c[4]]+w[c[5]]; }
  void loops(){ LP_.clear(); if(b)for(int k=0;k<840;k++){ int s=0; bool ok=true; for(int l=0;l<6;l++){ int c=circ[k][l]; if(g[c]>=0){ if(s>>g[c]&1)ok=false; s|=1<<g[c]; } } if(ok)LP_.push_back(k); } }
};
struct Tup{ int8_t s[7]; int8_t nk=0, no=0; int8_t grp[7+24]; uint16_t ov[7]; };   // supports, number of merged components, group of every support and node component, classes met twice
#include "priced.hpp"
struct Batch:Chain{
  FILE*cert=nullptr;                                       // env CERT: every sweep is written out for check_groups.py
  void write(const int*q,const int*v,const int*e){ if(!cert)return; fputs("SWEEP",cert); for(int c=0;c<720;c++)fprintf(cert," %d",q[c]); for(int p=0;p<NP;p++)fprintf(cert," %d",v[ct.out[p]]); for(int p=0;p<NP;p++)fprintf(cert," %d",e[p]); fputs("\n",cert); }
  FRing fq; PRing pr; vector<int64_t> rooms; alignas(64) float fw[736],fu[856],fh[N]; double fr=1e9;       // the best weights of the last solve; what each set left may waste
  vector<int> V; vector<Tup> Ts; vector<float> yT,f1,f2; int KK=0; u64 bits=0, killed=0;
  float sm[504],mn[504]; vector<double> r_; float th=.03f;
  // the solver works on at most NW sets, those with the most room; the others are only swept
  vector<Tup> Wk; vector<float> yW; vector<int> ix; int NW=300;
  void working(){ const size_t m=Ts.size(); ix.resize(m); for(size_t i=0;i<m;i++)ix[i]=int(i); if(m>size_t(NW)){ const int64_t top=1ll<<50; auto key=[&](int a){ return rooms[size_t(a)]+(yT[size_t(a)]>1e-4f?top:0); }; nth_element(ix.begin(),ix.begin()+NW,ix.end(),[&](int a,int c){ return key(a)>key(c); }); ix.resize(size_t(NW)); }
    Wk.clear(); yW.clear(); float s=0; for(int a:ix){ Wk.push_back(Ts[size_t(a)]); yW.push_back(max(yT[size_t(a)],1e-4f)); s+=yW.back(); } for(float&y:yW)y/=s; }
  void back(){ fill(yT.begin(),yT.end(),0.f); for(size_t i=0;i<ix.size();i++)yT[size_t(ix[i])]=yW[i]; }
  void values(const float*w,vector<float>&f){ float W=0; for(int c=0;c<720;c++)if(g[c]<0)W+=w[c]; float cv[24]; for(int c=0;c<720;c++)if(g[c]>=0)cv[g[c]]=w[c];
    for(size_t a=0;a<V.size();a++){ float s=0,m=1e9; for(int k=0;k<30;k++){ int c=scl[V[a]][k]; m=min(m,w[c]); if(g[c]<0)s+=w[c]; } sm[a]=s; mn[a]=m; }
    f.resize(Wk.size()); for(size_t i=0;i<Wk.size();i++){ const Tup&T=Wk[i]; float v=W, q[31]; for(int k=0;k<T.nk;k++)q[k]=1e9; for(int j=0;j<KK;j++){ v-=sm[T.s[j]]; q[T.grp[j]]=min(q[T.grp[j]],mn[T.s[j]]); } for(int j=0;j<n;j++)q[T.grp[KK+j]]=min(q[T.grp[KK+j]],cv[j]); for(int j=0;j<T.no;j++)v+=w[T.ov[j]]; for(int k=0;k<T.nk;k++)v+=q[k]; f[i]=v; } }
  // whole numbers: removes every T that is impossible; returns the largest room left
  static int qs(const int*q,int k){ const uint16_t*c=circ[k]; return q[c[0]]+q[c[1]]+q[c[2]]+q[c[3]]+q[c[4]]+q[c[5]]; }
  double sweep(const float*w,const float*u,const float*h,bool give=false){ int q[720],v[840],e[NP+1],vb[840]; e[NP]=0; for(int p=0;p<NP;p++)e[p]=int(lrintf(max(0.f,min(8.f,h[p]))*float(1<<20))); for(int c=0;c<720;c++)q[c]=int(lrintf(max(-8.f,min(8.f,w[c]))*float(1<<20))); for(int k=0;k<840;k++)v[k]=int(lrintf(max(-60.f,min(60.f,u[k]))*float(1<<20)));
    write(q,v,e);
    for(int k=0;k<840;k++){ vb[k]=-v[k]; for(int j=0;j<6;j++)vb[k]+=e[ct.ip[k][j]]; } int Q=1; for(int p=0;p<np;p++){ int s=vb[in_[p]]-e[pl[p]]; for(int l=0;l<6&&lim[l][p]<1.5e9f;l++){ s+=q[rc[l][p]]; if(lim[l][p]<2)Q=max(Q,s+v[ou[l][p]]-e[pe[l][p]]); } }
    int64_t W=0; int m0=0; int64_t cv[24]{}; for(int c=0;c<720;c++){ m0=min(m0,q[c]); if(g[c]<0)W+=q[c]; else cv[g[c]]=q[c]; } int64_t base=int64_t(t)*Q-int64_t(m0)*b; int L=-(1<<30); if(b){ for(int k2:LP_)L=max(L,qs(q,k2)); base+=int64_t(b)*L; }
    int64_t S_[504],M_[504]; for(size_t a=0;a<V.size();a++){ int64_t s=0,m=1ll<<40; for(int k=0;k<30;k++){ int c=scl[V[a]][k]; m=min<int64_t>(m,q[c]); if(g[c]<0)s+=q[c]; } S_[a]=s; M_[a]=m; }
    rooms.clear(); size_t o=0; int64_t R=-1; for(size_t i=0;i<Ts.size();i++){ const Tup&T=Ts[i]; int64_t f=W, z[31]; for(int k=0;k<T.nk;k++)z[k]=1ll<<40; for(int j=0;j<KK;j++){ f-=S_[T.s[j]]; z[T.grp[j]]=min(z[T.grp[j]],M_[T.s[j]]); } for(int j=0;j<n;j++)z[T.grp[KK+j]]=min(z[T.grp[KK+j]],cv[j]); for(int j=0;j<T.no;j++)f+=q[T.ov[j]]; for(int k=0;k<T.nk;k++)f+=z[k];
      if(base-f<0&&!NOKILL){ killed++; continue; } R=max(R,base-f); rooms.push_back(base-f); Ts[o]=T; yT[o]=yT[i]; o++; }
    Ts.resize(o); yT.resize(o);
    if(o)for(int p=0;p<np;p++){ int s2=vb[in_[p]]-e[pl[p]]; for(int l=0;l<6&&lim[l][p]<1.5e9f;l++){ s2+=q[rc[l][p]]; if(lim[l][p]<2&&int64_t(Q)-(s2+v[ou[l][p]]-e[pe[l][p]])>R){ lim[l][p]=1e9f; x[l][p]=xa[l][p]=0; } } }
    if(o&&b)drop(LP_,z,lv,q,L,R);      // a loop that alone wastes more than R
    if(give&&o){ pr.Q=Q; pr.m0=m0; pr.L=L; copy(q,q+720,pr.q); copy(q,q+720,fq.q); fq.m0=m0; fq.Q=Q; fq.L=L; fq.es.clear(); for(int p:pr.pl)fill_n(&pr.base[size_t(p)*8],8,PRing::NO); pr.pl.clear(); for(int p=0;p<np;p++){ int s2=vb[in_[p]]-e[pl[p]]; bool a=false; for(int l=0;l<6&&lim[l][p]<1.5e9f;l++){ s2+=q[rc[l][p]]; if(lim[l][p]<2){ int c=Q-(s2+v[ou[l][p]]-e[pe[l][p]]); if(c<=R){ pr.base[size_t(pl[p])*8+size_t(l)+1]=c; fq.es.push_back({c,uint16_t(pl[p]),uint8_t(l+1)}); a=true; } } } if(a)pr.pl.push_back(pl[p]); }
      pr.LP.clear(); if(b)for(int k2:LP_)if(L-qs(q,k2)<=R)pr.LP.push_back({k2,L-qs(q,k2)}); fq.LP=pr.LP; }
    return double(R)/Q; }
  // for the companion search: once more with the best weights
  void giverooms(){ rooms.clear(); sweep(fw,fu,fh,true); }
  void drop(vector<int>&V_,float*z_,float*l_,const int*q,int top,int64_t R){ size_t o=0; float a=0,s=0; for(size_t i=0;i<V_.size();i++){ a+=z_[i]; if(int64_t(top)-qs(q,V_[i])>R)continue; V_[o]=V_[i]; z_[o]=z_[i]; l_[o]=l_[i]; s+=z_[i]; o++; } if(o<V_.size()){ V_.resize(o); if(s>1e-4f)for(size_t i=0;i<o;i++)z_[i]*=a/s; } }
  void repair(const float*w0,const float*u0,const float*h0,float*out){ memcpy(out,w0,736*4); alignas(64) static thread_local X v; for(int r=0;r<3;r++){ A(out,u0,h0,v); float cut[736]{}; float mx=0;
      for(int p=0;p<np;p++){ float m=0; for(int l=5;l>=0;l--){ m=max(m,(v[l][p]-lim[l][p])/float(l+1)); if(m>0){ int c=rc[l][p]; cut[c]=max(cut[c],m); mx=max(mx,m); } } } if(mx<1e-5f)break; float k[24]{}; for(int c=0;c<720;c++)if(g[c]>=0)k[g[c]]=max(k[g[c]],cut[c]); for(int c=0;c<720;c++)out[c]-=g[c]>=0?k[g[c]]:cut[c]; } }
  // demand on the classes: the T with weights yT, a merged component asks for one meeting at its cheapest classes
  void demand(const float*w,float*d){ fill_n(d,736,0.f); float cv[24],cd[24]{}; for(int c=0;c<720;c++)if(g[c]>=0)cv[g[c]]=w[c]; static thread_local vector<float> sd,md; sd.assign(V.size(),0); md.assign(V.size(),0); float all=0;
    for(size_t i=0;i<Wk.size();i++){ float y=yW[i]; if(y<1e-5f)continue; all+=y; const Tup&T=Wk[i]; float q[31],z[31]; for(int k=0;k<T.nk;k++){ q[k]=1e9; z[k]=0; } for(int j=0;j<KK;j++)q[T.grp[j]]=min(q[T.grp[j]],mn[T.s[j]]); for(int j=0;j<n;j++)q[T.grp[KK+j]]=min(q[T.grp[KK+j]],cv[j]);
      float a[31]; for(int j=0;j<KK+n;j++){ float m=j<KK?mn[T.s[j]]:cv[j-KK]; float e=m-q[T.grp[j]]; a[j]=e<4*th?1/(1+e/th*(1+e/th)):0; z[T.grp[j]]+=a[j]; } for(int j=0;j<KK+n;j++){ float p=y*a[j]/z[T.grp[j]]; if(j<KK)md[size_t(T.s[j])]+=p; else cd[j-KK]+=p; }
      for(int j=0;j<KK;j++)sd[size_t(T.s[j])]+=y; for(int j=0;j<T.no;j++)d[T.ov[j]]+=y; }
    for(int c=0;c<720;c++)if(g[c]<0)d[c]+=all; else d[c]+=cd[g[c]]/float(size[g[c]]);
    for(size_t s=0;s<V.size();s++)if(sd[s]>0){ float a[30],z=0; for(int k=0;k<30;k++){ float e=w[scl[V[s]][k]]-mn[s]; a[k]=e<4*th?1/(1+e/th*(1+e/th)):0; z+=a[k]; } for(int k=0;k<30;k++){ int c=scl[V[s]][k]; if(g[c]<0)d[c]-=sd[s]; d[c]+=md[s]*a[k]/z; } } }
  // a warm start: the state of a node whose sets include these.  Its banned rows stay banned
  struct WS{ X x,lim; alignas(64) float w[736],u[856],h[N]; float z[840],lamL; };
  void keepstate(WS&s){ for(int l=0;l<6;l++){ fill_n(s.lim[l],N,2e9f); fill_n(s.x[l],N,0.f); for(int i=0;i<np;i++){ s.lim[l][pl[i]]=lim[l][i]; s.x[l][pl[i]]=x[l][i]; } } memcpy(s.w,w,sizeof s.w); memcpy(s.u,u,sizeof s.u); memcpy(s.h,h,sizeof s.h); s.lamL=lamL; fill_n(s.z,840,0.f); for(size_t a=0;a<LP_.size();a++)s.z[LP_[a]]=z[a]; }
  bool NOKILL=getenv("NOKILL")!=nullptr;                 // tests only
  float ETA=.06f; float MF=-.6f; int WMIN=100; float SN=.9f,SR=.85f;
  // false: every T is impossible.  Else Ts holds those left
  bool solve(const B12*C,int nc,int b_,int t_,int iters,bool trace=false,const WS*from=nullptr){ setup(C,nc); if(from)for(int l=0;l<6;l++)for(int p=0;p<NP;p++)fl[l][p]=max(fl[l][p],from->lim[l][p]); compact(fl); b=b_; t=t_; loops(); if(b&&LP_.empty())return false;
    memset(x,0,sizeof x); memset(u,0,sizeof u); memset(h,0,sizeof h); for(int c=0;c<736;c++)w[c]=c<720?1.f/6:0; if(!from)yT.assign(Ts.size(),1.f/float(Ts.size())); fill_n(z,LP_.size(),float(b)/float(max<size_t>(LP_.size(),1))); lamL=1;
    if(from){ for(int l=0;l<6;l++)for(int i=0;i<np;i++)x[l][i]=lim[l][i]<2?from->x[l][pl[i]]:0; memcpy(w,from->w,sizeof w); memcpy(u,from->u,sizeof u); memcpy(h,from->h,sizeof h); lamL=from->lamL; carry(LP_,z,from->z,float(b)); float s[24]{}; for(int c=0;c<720;c++)if(g[c]>=0)s[g[c]]+=w[c]; for(int c=0;c<720;c++)if(g[c]>=0)w[c]=s[g[c]]/float(size[g[c]]); }
    if(Ts.size()>size_t(NW)){ repair(w,u,h,fw); sweep(fw,u,h); if(Ts.empty())return false; } working(); values(w,f1); A(w,u,h,ax); At(x,gw,gu,gh); for(size_t a=0;a<LP_.size();a++)lv[a]=lo(w,LP_[a]);
    memset(xa,0,sizeof xa); memset(wa,0,sizeof wa); memset(ua,0,sizeof ua); memset(ha,0,sizeof ha); int since=0; float d[736]; double lastR=1e9; size_t lastn=Ts.size(); const float sg=ETA/om, tw=ETA*om; const float mufloor=b?MF:-7.f;
    for(int it=1;it<=iters;it++){ its++; demand(w,d); for(size_t a=0;a<LP_.size();a++)if(z[a]>0)for(int l=0;l<6;l++)gw[circ[LP_[a]][l]]+=z[a]; for(int c=0;c<720;c++)d[c]-=gw[c]; tie(d); for(int c=0;c<720;c++)w2[c]=max(mufloor,w[c]+tw*d[c]/(g[c]<0?1.f:4.f)); for(int c=720;c<736;c++)w2[c]=0; for(int k=0;k<840;k++)u2[k]=u[k]-tw*gu[k]; for(int k=840;k<856;k++)u2[k]=0; for(int p=0;p<N;p++)h2[p]=max(0.f,h[p]-tw*HS*gh[p]);
      A(w2,u2,h2,ax2); __m512 Sg=_mm512_set1_ps(sg), two=_mm512_set1_ps(2), zz=_mm512_setzero_ps(); for(int l=0;l<6;l++)for(int p=0;p<npv;p+=16){ __m512 q=_mm512_max_ps(zz,_mm512_fmadd_ps(Sg,_mm512_sub_ps(_mm512_fmsub_ps(two,_mm512_load_ps(ax2[l]+p),_mm512_load_ps(ax[l]+p)),_mm512_load_ps(lim[l]+p)),_mm512_load_ps(x[l]+p))); _mm512_store_ps(x[l]+p,q); _mm512_store_ps(xa[l]+p,_mm512_add_ps(q,_mm512_load_ps(xa[l]+p))); }
      if(b)lstep(LP_,z,lv,lamL,float(b),tw,sg);
      values(w2,f2); { float lo_=1e9; for(size_t i=0;i<Wk.size();i++){ f1[i]=2*f2[i]-f1[i]; lo_=min(lo_,f1[i]); } float s=0; for(size_t i=0;i<Wk.size();i++){ float e=GA*(f1[i]-lo_); yW[i]=max(yW[i],1e-7f)*(e<20?expf(-e):0.f); s+=yW[i]; } for(size_t i=0;i<Wk.size();i++)yW[i]/=s; f1=f2; }
      swap(w,w2); swap(u,u2); swap(h,h2); swap(ax,ax2); At(x,gw,gu,gh); since++; for(int c=0;c<720;c++)wa[c]+=w[c]; for(int k=0;k<840;k++)ua[k]+=u[k]; for(int p=0;p<N;p++)ha[p]+=h[p];
      if(it%25==0){ alignas(64) float o[736],zw[736]{},zu[856]{}; alignas(64) static thread_local float zh[N]; float is=1.f/float(since); for(int c=0;c<720;c++)zw[c]=wa[c]*is; for(int k=0;k<840;k++)zu[k]=ua[k]*is; for(int p=0;p<N;p++)zh[p]=ha[p]*is; repair(zw,zu,zh,o); back(); double r1=1e8,r2=1e8; if(it%100==25)fr=1e9; alignas(64) float o2[736]; repair(w,u,h,o2); bool one=!b&&Ts.size()>4000, avg=true; if(one){ vector<float> a1,a2; values(o,a1); values(o2,a2); avg=*min_element(a1.begin(),a1.end())>=*min_element(a2.begin(),a2.end()); }
        if(!one||avg){ r1=sweep(o,zu,zh); if(r1<fr){ fr=r1; memcpy(fw,o,sizeof fw); memcpy(fu,zu,sizeof fu); memcpy(fh,zh,sizeof fh); } } if(!Ts.empty()&&(!one||!avg)){ r2=sweep(o2,u,h); if(r2<fr){ fr=r2; memcpy(fw,o2,sizeof fw); memcpy(fu,u,sizeof fu); memcpy(fh,h,sizeof fh); } } if(trace)printf("%d: left %zu room average %.2f now %.2f rows %d loops %zu\n",it,Ts.size(),r1,r2,np,LP_.size()); if(Ts.empty())return false; working(); values(w,f1); At(x,gw,gu,gh);
        if(it%100==0){ double R=min(r1,r2); compactx(); if(float(Ts.size())>float(lastn)*SN&&R>lastR*SR&&it>=(from?WMIN:200)){ back(); return true; } lastR=min(R,lastR); lastn=Ts.size(); memset(xa,0,sizeof xa); memset(wa,0,sizeof wa); memset(ua,0,sizeof ua); memset(ha,0,sizeof ha); since=0; } } }
    back(); return true; }
  void lstep(const vector<int>&V_,float*z_,float*l_,float&lam_,float n_,float tw,float sg){ float s=0; for(size_t a=0;a<V_.size();a++)s+=z_[a]; lam_+=tw*.1f*(s-n_); for(size_t a=0;a<V_.size();a++){ float v=lo(w2,V_[a]); z_[a]=min(n_,max(0.f,z_[a]+sg*(2*v-l_[a]-lam_))); l_[a]=v; } }
  void carry(const vector<int>&V_,float*z_,const float*f,float n_){ float s=0; for(int k:V_)s+=f[k]; if(s<1e-3f)return; for(size_t a=0;a<V_.size();a++)z_[a]=f[V_[a]]*n_/s; }
  float GA=.3f;
  void compactx(){ static thread_local X sx_,sl; for(int l=0;l<6;l++){ fill_n(sl[l],N,2e9f); fill_n(sx_[l],N,0.f); for(int i=0;i<np;i++){ sl[l][pl[i]]=lim[l][i]; sx_[l][pl[i]]=x[l][i]; } } compact(sl); for(int l=0;l<6;l++){ for(int i=0;i<np;i++)x[l][i]=sx_[l][pl[i]]; for(int i=np;i<npv;i++)x[l][i]=0; } A(w,u,h,ax); At(x,gw,gu,gh); }
};
