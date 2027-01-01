// priced.hpp: the companion search of ring.hpp with the weights of groups.hpp.  With the weights of a node a row wastes
//   Q - w(row) - u(end block) + u(start block) - H(start block) + h(start) + h(end) >= 0,
// and a set T leaves room for a waste of tQ + bL - mu b - f_T by all rows and loops together.  A piece that meets a component in a class
// above the least of that component wastes the difference as well, and so does a second cover of a missing class (its weight less mu).
struct PRing{
  static const int NO=1<<30; vector<int> base=vector<int>(NP*8,NO), cost=vector<int>(NP*8,NO); vector<int> pl; int q[720]; int m0=0,L=0,Q=1; vector<pair<int,int>> LP; // the node: live rows, loops with their waste
  int t=0,B=0,len=0; u64 rows=0,cap=0; bool over=false; int g[720]; uint8_t vis[720]; int gv[24]; vector<pair<int,int>> path; vector<int> lps; int s0=0; B12 cp[24]; int nc=0; int ex[720];
  // x: a second cover.  C: the components now, the loops placed among them.  room: what may still be wasted
  bool rec(int q_,int i,int n,int left){ if(i==t){ if(n!=len)return false; for(int k=0;k<5;k++)if(j3[k][q_]==s0)return closed(); return false; }
    for(int k=0;k<5;k++){ int p=j3[k][q_]; const int*co=&cost[size_t(p)*8]; if(co[7]>left)continue; const uint16_t*R=RC[p]; int cs=0; bool win=false;
      for(int l=1;l<=6;l++){ int x=R[l-1]; if(vis[x])break; if(g[x]>=0){ if(gv[g[x]])break; gv[g[x]]=1; } vis[x]=1; cs=l;
        if(co[l]<=left&&n+l+6*(t-i-1)-hmin[t-i-1]>=len&&n+l+(t-i-1)<=len){ if(++rows>cap){ over=true; break; } path.push_back({p,l}); if(rec(RQ[p][l-1],i+1,n+l,left-co[l])){ win=true; break; } path.pop_back(); if(over)break; } }
      for(int l=0;l<cs;l++){ vis[R[l]]=0; if(g[R[l]]>=0)gv[g[R[l]]]=0; } if(win)return true; if(over)return false; }
    return false; }
  bool rest(const B12*C0,int n0,int b){ B12 u{}; for(int c=0;c<n0;c++)for(int i=0;i<12;i++)u.w[i]|=C0[c].w[i]; int x=-1; for(int c=0;c<720&&x<0;c++)if(!(u.w[c>>6]>>(c&63)&1))x=c; if(!b)return x<0&&n0==1;
    for(int j=0;j<(x<0?840:7);j++){ int k=x<0?j:cof[x][j]; B12 C[24]; copy(C0,C0+n0,C); int n=n0; if(!Ring::join(C,n,Ci[k]))continue; lps.push_back(k); if(rest(C,n,b-1))return true; lps.pop_back(); } return false; }
  bool closed(){ B12 r{}; for(auto[p,l]:path)for(int x=0;x<l;x++){ int c=RC[p][x]; r.w[c>>6]|=1ull<<(c&63); } B12 C[24]; copy(cp,cp+nc,C); int n=nc; if(!Ring::join(C,n,r))return false; return rest(C,n,B); }
  bool search(const B12*C,int n,int b,int room){ if(room<0)return false; for(int c=0;c<720;c++)g[c]=-1; int M=720; for(int k=0;k<n;k++)for(int i=0;i<12;i++)for(u64 z=C[k].w[i];z;z&=z-1){ g[i*64+__builtin_ctzll(z)]=k; M--; }
    len=M+n-5*b; if(len>6*t-hmin[t]||len<t)return false; int cnt[720]{};
    for(int p:pl){ const int*bo=&base[size_t(p)*8]; int*co=&cost[size_t(p)*8]; const uint16_t*R=RC[p]; int e=0; unsigned s=0; fill_n(co,8,NO); bool dead=false; for(int l=1;l<=6;l++){ int x=R[l-1]; if(g[x]>=0){ if(s>>g[x]&1)dead=true; s|=1u<<g[x]; e+=ex[x]; } if(dead)break; if(bo[l]<NO&&bo[l]+e<=room){ co[l]=bo[l]+e; co[7]=min(co[7],co[l]); for(int j=0;j<l;j++)cnt[R[j]]++; } } }
    if(b)for(auto[k,ws]:LP){ int e=ws; unsigned s=0; bool ok=true; for(int l=0;l<6;l++){ int x=circ[k][l]; if(g[x]>=0){ if(s>>g[x]&1)ok=false; s|=1u<<g[x]; e+=ex[x]; } } if(ok&&e<=room)for(int l=0;l<6;l++)cnt[circ[k][l]]++; }
    int bx=-1; for(int c=0;c<720;c++)if(g[c]<0&&(bx<0||cnt[c]<cnt[bx]))bx=c; if(bx<0){ over=true; return false; } if(!cnt[bx])return false;
    copy(C,C+n,cp); nc=n; B=b; memset(vis,0,sizeof vis); memset(gv,0,sizeof gv);
    for(int j=0;j<7;j++)for(int a=0;a<6;a++){ int p=circq[cof[bx][j]][a]; const int*co=&cost[size_t(p)*8]; if(co[7]>room)continue; const uint16_t*R=RC[p]; int at=0; while(R[at]!=bx)at++;
      for(int l=at+1;l<=6;l++)if(co[l]<=room){ s0=p; for(int x=0;x<l;x++){ vis[R[x]]=1; if(g[R[x]]>=0)gv[g[R[x]]]=1; } path.assign(1,{p,l}); bool win=rec(RQ[p][l-1],1,l,room-co[l]); for(int x=0;x<l;x++){ vis[R[x]]=0; if(g[R[x]]>=0)gv[g[R[x]]]=0; } if(win)return true; if(over)return false; } }
    if(b)for(auto[k,ws]:LP){ bool has=false; for(int l=0;l<6;l++)has|=circ[k][l]==bx; if(!has)continue; int gg[720]; copy(g,g+720,gg); int e=ws; for(int l=0;l<6;l++){ int x=circ[k][l]; if(g[x]>=0)e+=ex[x]; } if(e>room)continue; B12 D[24]; copy(C,C+n,D); int m=n; if(!Ring::join(D,m,Ci[k]))continue;
      int old[6]; for(int l=0;l<6;l++){ int x=circ[k][l]; old[l]=ex[x]; if(g[x]<0)ex[x]=q[x]-m0; } lps.push_back(k); bool r=search(D,m,b-1,room-e); for(int l=0;l<6;l++)ex[circ[k][l]]=old[l]; if(r)return true; lps.pop_back(); copy(gg,gg+720,g); if(over)return false; }
    return false; }
  // C: the components of the set, room: what it may waste
  bool run(const B12*C,int n,int rows_,int loops,int64_t room,u64 cp_){ t=rows_; rows=0; cap=cp_; over=false; path.clear(); lps.clear(); fill_n(ex,720,0); for(int k=0;k<n;k++){ int m=NO; for(int i=0;i<12;i++)for(u64 z=C[k].w[i];z;z&=z-1)m=min(m,q[i*64+__builtin_ctzll(z)]); for(int i=0;i<12;i++)for(u64 z=C[k].w[i];z;z&=z-1){ int c=i*64+__builtin_ctzll(z); ex[c]=q[c]-m; } } return search(C,n,loops,int(min<int64_t>(room,NO-1))); }
};
// the same search for the many sets of one node: the live rows are bits, so that a set costs a few microseconds before its first row
struct FRing{
  static const int NO=1<<30, WM=(NP*6+511)/512*8; typedef vector<u64> Bits;
  int q[720],m0=0,L=0,Q=1,t=0,n0=0,KK=0; vector<int> base=vector<int>(NP*8,NO); vector<int> used;       // used: starts written in base
  struct E{ int c; uint16_t p; uint8_t l; }; vector<E> es; int Wn=0; vector<Bits> con,cov; vector<Bits> lcon; vector<pair<int,int>> LP; int Ln=0; vector<array<u64,16>> lcov,lsup; vector<Bits> rl;   // con: rows that meet support a twice; cov: rows through a class; rl: rows that meet loop k twice
  vector<int> V; const Tup*T=nullptr; uint8_t lab0[720],lab[720]; int free0=0,fs[504]; int cv[24],ms[504];
  int gm[48],gm0[48],mn[48],ng=0; uint8_t vis[720]; int gv[48]; u64 rows=0,cap=0; bool over=false; int len=0,s0=0,B=0; vector<pair<int,int>> path; vector<int> lps; B12 fre;
  const B12*nodeC=nullptr;
  // the node: components C, supports V_, weights q (all classes), rows with their waste, loops with theirs
  void build(const B12*C,int n,const vector<int>&V_,int K,int t_){ t=t_; n0=n; KK=K; V=V_; nodeC=C; sort(es.begin(),es.end(),[](const E&a,const E&b){ return a.c<b.c; }); Wn=int(es.size()+63)/64; memset(lab0,255,720); for(int k=0;k<n;k++){ cv[k]=NO; for(int i=0;i<12;i++)for(u64 z=C[k].w[i];z;z&=z-1){ int c=i*64+__builtin_ctzll(z); lab0[c]=uint8_t(k); cv[k]=min(cv[k],q[c]); } } free0=0; for(int c=0;c<720;c++)free0+=lab0[c]==255;
    for(int p:used)fill_n(&base[size_t(p)*8],8,NO); used.clear(); for(auto&e:es){ int*b=&base[size_t(e.p)*8]; if(b[7]==NO)used.push_back(e.p); b[e.l]=e.c; b[7]=min(b[7],e.c); }
    con.assign(V.size(),Bits(size_t(Wn),0)); cov.assign(720,Bits(size_t(Wn),0)); rl.assign(LP.size(),Bits(size_t(Wn),0)); static thread_local vector<vector<int>> of,ol; of.assign(720,{}); ol.assign(720,{}); for(size_t a=0;a<V.size();a++){ fs[a]=0; ms[a]=NO; for(int k=0;k<30;k++){ int c=scl[V[a]][k]; of[c].push_back(int(a)); fs[a]+=lab0[c]==255; ms[a]=min(ms[a],q[c]); } } for(size_t a=0;a<LP.size();a++)for(int l=0;l<6;l++)ol[circ[LP[a].first][l]].push_back(int(a));
    need(LP.size()<=1024,"loops"); Ln=int(LP.size()+63)/64; lcov.assign(720,{}); lsup.assign(V.size(),{}); for(size_t a=0;a<LP.size();a++)for(int l=0;l<6;l++)lcov[circ[LP[a].first][l]][a>>6]|=1ull<<(a&63); for(size_t a=0;a<V.size();a++)for(size_t k=0;k<LP.size();k++){ int h=0; for(int l=0;l<6;l++){ int c=circ[LP[k].first][l]; h+=S[V[a]].w[c>>6]>>(c&63)&1; } if(h>1)lsup[a][k>>6]|=1ull<<(k&63); }
    for(size_t i=0;i<es.size();i++){ const uint16_t*R=RC[es[i].p]; u64 bit=1ull<<(i&63); size_t w=i>>6; static thread_local vector<int> hs,hl; hs.assign(V.size(),0); hl.assign(LP.size(),0); for(int l=0;l<es[i].l;l++){ int c=R[l]; cov[c][w]|=bit; for(int a:of[c])if(++hs[size_t(a)]==2)con[size_t(a)][w]|=bit; for(int a:ol[c])if(++hl[size_t(a)]==2)rl[size_t(a)][w]|=bit; } } }
  int extra(int c)const{ int k=lab[c]; return k==255?0:k<n0+KK?q[c]-mn[gm0[k]]:q[c]-m0; }
  bool rec(int q_,int i,int n,int left){ if(i==t){ if(n!=len)return false; for(int k=0;k<5;k++)if(j3[k][q_]==s0)return closed(); return false; }
    for(int k=0;k<5;k++){ int p=j3[k][q_]; const int*co=&base[size_t(p)*8]; if(co[7]>left)continue; const uint16_t*R=RC[p]; int cs=0,e=0; bool win=false;
      for(int l=1;l<=6;l++){ int x=R[l-1]; if(vis[x])break; int g=lab[x]; if(g!=255){ int y=gm[g]; if(gv[y])break; gv[y]=1; e+=extra(x); } vis[x]=1; cs=l; if(e>left)break;
        if(co[l]<=left-e&&n+l+6*(t-i-1)-hmin[t-i-1]>=len&&n+l+(t-i-1)<=len){ if(++rows>cap){ over=true; break; } path.push_back({p,l}); if(rec(RQ[p][l-1],i+1,n+l,left-e-co[l])){ win=true; break; } path.pop_back(); if(over)break; } }
      for(int l=0;l<cs;l++){ vis[R[l]]=0; if(lab[R[l]]!=255)gv[gm[lab[R[l]]]]=0; } if(win)return true; if(over)return false; }
    return false; }
  bool closed(){ B12 C[24]; int n=n0; copy(nodeC,nodeC+n0,C); for(int j=0;j<KK;j++)if(!Ring::join(C,n,S[V[size_t(T->s[j])]]))return false; for(int k:lps)if(!Ring::join(C,n,Ci[k]))return false; B12 r{}; for(auto[p,l]:path)for(int x=0;x<l;x++){ int c=RC[p][x]; r.w[c>>6]|=1ull<<(c&63); } if(!Ring::join(C,n,r))return false; PRing z; bool f=z.rest(C,n,B); if(f)lps.insert(lps.end(),z.lps.begin(),z.lps.end()); return f; }
  // al, ll: rows and loops not yet excluded.  M: missing classes, comps: components now
  bool search(const u64*al,const u64*ll,int b,int room,int M,int comps,int depth){ if(room<0)return false; len=M+comps-5*b; if(len>6*t-hmin[t]||len<t)return false; int bx=-1,bn=NO;
    for(int i=0;i<12;i++)for(u64 z=fre.w[i];z;z&=z-1){ int c=i*64+__builtin_ctzll(z); int s=0; if(b)for(int j=0;j<Ln;j++)s+=__builtin_popcountll(ll[j]&lcov[c][size_t(j)]); const u64*y=cov[c].data(); for(int j=0;j<Wn&&s<bn;j++)s+=__builtin_popcountll(al[j]&y[j]); if(s<bn){ bn=s; bx=c; if(!s)return false; } }
    if(bx<0){ over=true; return false; } const int len_=len; B=b;
    for(int j=0;j<7;j++)for(int a=0;a<6;a++){ int p=circq[cof[bx][j]][a]; const int*co=&base[size_t(p)*8]; if(co[7]>room)continue; const uint16_t*R=RC[p]; int at=0; while(R[at]!=bx)at++; int e=0,cs=0; bool win=false;
      for(int l=1;l<=6;l++){ int x=R[l-1]; int g=lab[x]; if(g!=255){ int y=gm[g]; if(gv[y])break; gv[y]=1; e+=extra(x); } vis[x]=1; cs=l; if(l>at&&co[l]<=room-e){ s0=p; path.assign(1,{p,l}); if(++rows>cap)over=true; else win=rec(RQ[p][l-1],1,l,room-e-co[l]); if(win||over)break; } }
      for(int l=0;l<cs;l++){ vis[R[l]]=0; if(lab[R[l]]!=255)gv[gm[lab[R[l]]]]=0; } if(win)return true; if(over)return false; }
    if(b)for(int y=0;y<Ln;y++)for(u64 z=ll[y]&lcov[bx][size_t(y)];z;z&=z-1){ int k=y*64+__builtin_ctzll(z); const uint16_t*cc=circ[LP[size_t(k)].first]; int e=LP[size_t(k)].second; bool ok=true; bool hit[48]{}; int nh=0; for(int l=0;l<6;l++){ int c=cc[l]; if(lab[c]!=255){ int g=gm[lab[c]]; if(hit[g])ok=false; else nh++; hit[g]=true; e+=extra(c); } } if(!ok||e>room)continue;
        int og[48]; copy(gm,gm+48,og); B12 of=fre; int me=n0+KK+depth, G=ng+depth; for(int i=0;i<me;i++)if(hit[gm[i]])gm[i]=G; gm[me]=G; int nf=0; int fc[6]; for(int l=0;l<6;l++){ int c=cc[l]; if(lab[c]==255){ lab[c]=uint8_t(me); fre.w[c>>6]&=~(1ull<<(c&63)); fc[nf++]=c; } }
        u64 a2[WM],l2[16]; for(int i=0;i<Wn;i++)a2[i]=al[i]&~rl[size_t(k)][size_t(i)]; copy(ll,ll+16,l2); lps.push_back(LP[size_t(k)].first); bool r=search(a2,l2,b-1,room-e,M-nf,comps-nh+1,depth+1); if(!r)lps.pop_back(); for(int i=0;i<nf;i++)lab[fc[i]]=255; fre=of; copy(og,og+48,gm); len=len_; B=b; if(r)return true; if(over)return false; }
    return false; }
  void begin(){ copy(lab0,lab0+720,lab); memset(vis,0,sizeof vis); memset(gv,0,sizeof gv); }
  // one set
  bool run(const Tup&T_,int b,int64_t room_,u64 cap_){ T=&T_; int room=int(min<int64_t>(room_,NO-1)); rows=0; cap=cap_; over=false; path.clear(); lps.clear(); ng=T_.nk; for(int j=0;j<KK;j++)gm[n0+j]=T_.grp[j]; for(int j=0;j<n0;j++)gm[j]=T_.grp[KK+j]; copy(gm,gm+48,gm0); for(int k=0;k<ng;k++)mn[k]=NO; for(int j=0;j<n0;j++)mn[gm[j]]=min(mn[gm[j]],cv[j]); int M=free0+T_.no; for(int j=0;j<KK;j++){ int a=T_.s[j]; mn[T_.grp[j]]=min(mn[T_.grp[j]],ms[a]); M-=fs[a]; }
    for(int i=0;i<12;i++)fre.w[i]=0; for(int j=0;j<KK;j++){ const uint16_t*c=scl[V[size_t(T_.s[j])]]; for(int k=0;k<30;k++)if(lab[c[k]]==255)lab[c[k]]=uint8_t(n0+j); } for(int c=0;c<720;c++)fre.w[c>>6]|=u64(lab[c]==255)<<(c&63);
    u64 al[WM],ll[16]; int m=int(upper_bound(es.begin(),es.end(),room,[](int r,const E&e){ return r<e.c; })-es.begin()); for(int i=0;i<Wn;i++)al[i]=m>=64*(i+1)?~0ull:m<=64*i?0:(1ull<<(m-64*i))-1; for(int j=0;j<KK;j++){ const u64*y=con[size_t(T_.s[j])].data(); for(int i=0;i<Wn;i++)al[i]&=~y[i]; }
    for(int i=0;i<16;i++)ll[i]=0; if(b)for(size_t k=0;k<LP.size();k++)if(LP[k].second<=room)ll[k>>6]|=1ull<<(k&63); if(b)for(int j=0;j<KK;j++)for(int i=0;i<Ln;i++)ll[i]&=~lsup[size_t(T_.s[j])][size_t(i)];
    bool r=search(al,ll,b,room,M,ng,0); for(int j=0;j<KK;j++){ const uint16_t*c=scl[V[size_t(T_.s[j])]]; for(int k=0;k<30;k++)lab[c[k]]=lab0[c[k]]; } return r; }
};
