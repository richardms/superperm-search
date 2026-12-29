// ring.hpp: B pure loops and one closed ordinary companion of t rows that finish a forest of components.
//
// Components: class sets that share no class.  M: the classes in none of them.  Wanted: loops and a companion that cover
// M and join everything into one tree, so the companion meets every component, loops included, exactly once.
// Whole-number weights w >= 0 on M, at most Q on every insertion circle.  A row or a loop of weight u wastes Q-u >= 0,
// and all t+B of them together waste at most (t+B)Q-w(M).  Rows and loops that waste more on their own are left out from the start.
// k rows in a row have at least hmin[k] holes (published chain row), so the rows still to come cannot hold more than that.
// Take the class of M with the fewest rows and loops left.  Either a loop covers it, or the companion does and starts there.
struct Ring{
  int t=0,B=0,len=0; u64 rows=0,cap=0; bool over=false; const int*w=nullptr; int Q=1, slack=0; static const int NO=1<<30;
  uint8_t vis[720];
  // What does not depend on b, one for every depth of loops: with t+b fixed the slack is the same for every b.
  struct Prep{ int8_t g[720]; int cnt[720]; bool okl[840]; int tot, m, slack; vector<int> cost=vector<int>(NP*8,NO), touched; };
  vector<unique_ptr<Prep>> preps; const int8_t*g=nullptr; const int*cost=nullptr; bool ready=false;
  int gv[24]; vector<pair<int,int>> path; vector<int> lps; int s0=0;
  B12 cp[24]; int nc=0;
  static bool join(B12*C,int&n,const B12&s){ for(int c=0;c<n;c++)if(sh(s,C[c])>1)return false; B12 u=s; int m=0;
    for(int c=0;c<n;c++)if(sh(s,C[c]))for(int i=0;i<12;i++)u.w[i]|=C[c].w[i]; else C[m++]=C[c]; C[m++]=u; n=m; return true; }
  bool rest(const B12*C0,int n0,int b){                 // the companion is one of the components: do b loops finish it?
    B12 u{}; for(int c=0;c<n0;c++)for(int i=0;i<12;i++)u.w[i]|=C0[c].w[i]; int x=-1; for(int c=0;c<720&&x<0;c++)if(!(u.w[c>>6]>>(c&63)&1))x=c;
    if(!b)return x<0&&n0==1;
    for(int j=0;j<(x<0?840:7);j++){ int k=x<0?j:cof[x][j]; B12 C[24]; copy(C0,C0+n0,C); int n=n0; if(!join(C,n,Ci[k]))continue; lps.push_back(k); if(rest(C,n,b-1))return true; lps.pop_back(); } return false; }
  bool closed(){ B12 r{}; for(auto[p,l]:path)for(int x=0;x<l;x++){ int c=RC[p][x]; r.w[c>>6]|=1ull<<(c&63); }
    B12 C[24]; copy(cp,cp+nc,C); int n=nc; if(!join(C,n,r))return false; return rest(C,n,B); }
  bool rec(int q,int i,int n,int left){                 // last mark q, i rows, n classes
    if(i==t){ if(n!=len)return false; for(int k=0;k<5;k++)if(j3[k][q]==s0)return closed(); return false; }
    for(int k=0;k<5;k++){ int p=j3[k][q],cs=0; const uint16_t*R=RC[p]; bool win=false; const int*co=&cost[size_t(p)*8]; if(co[7]>left)continue;   // co[7]: the least of the row
      for(int l=1;l<=6;l++){ int x=R[l-1]; if(vis[x])break; if(g[x]>=0){ if(gv[g[x]])break; gv[g[x]]=1; } vis[x]=1; cs=l;
        if(co[l]<=left&&n+l+6*(t-i-1)-hmin[t-i-1]>=len&&n+l+(t-i-1)<=len){ if(++rows>cap){ over=true; break; } path.push_back({p,l}); if(rec(RQ[p][l-1],i+1,n+l,left-co[l])){ win=true; break; } path.pop_back(); if(over)break; } }
      for(int l=0;l<cs;l++){ vis[R[l]]=0; if(g[R[l]]>=0)gv[g[R[l]]]=0; } if(win)return true; if(over)return false; }
    return false; }
  void prepare(Prep&P,const B12*C,int n,int all){        // all = t+b
    P.tot=P.m=0; for(int c=0;c<720;c++){ P.g[c]=-1; P.cnt[c]=0; } for(int k=0;k<n;k++)for(int i=0;i<12;i++)for(u64 z=C[k].w[i];z;z&=z-1)P.g[i*64+__builtin_ctzll(z)]=int8_t(k);
    for(int c=0;c<720;c++)if(P.g[c]<0){ P.m++; P.tot+=w[c]; }
    P.slack=all*Q-P.tot; if(P.slack<0)return;
    for(int p:P.touched)fill_n(&P.cost[size_t(p)*8],8,NO); P.touched.clear();
    for(int k=0;k<840;k++){ P.okl[k]=false; int u=0; int seen=0; bool ok=true; for(int l=0;l<6;l++){ int x=circ[k][l]; if(P.g[x]>=0){ if(seen>>P.g[x]&1)ok=false; seen|=1<<P.g[x]; } else u+=w[x]; }
      if(Q-u>P.slack)continue; P.okl[k]=ok;
      for(int a=0;a<6;a++){ int p=circq[k][a]; int*co=&P.cost[size_t(p)*8]; P.touched.push_back(p); int v=0, s=0; const uint16_t*R=RC[p]; co[7]=NO;
        for(int l=1;l<=6;l++){ int x=R[l-1]; if(P.g[x]>=0){ if(s>>P.g[x]&1)break; s|=1<<P.g[x]; } else v+=w[x]; co[l]=Q-v; if(co[l]<=P.slack){ co[7]=min(co[7],co[l]); for(int j=0;j<l;j++)P.cnt[R[j]]++; } } } } }
  bool search(const B12*C,int n,int b,size_t depth=0){  // b loops still to place, components C
    while(preps.size()<=depth)preps.push_back(make_unique<Prep>());
    Prep&P=*preps[depth]; if(depth||!ready)prepare(P,C,n,t+b); if(!depth)ready=true;
    g=P.g; cost=P.cost.data(); slack=P.slack; if(slack<0)return false; len=P.m+n-5*b; if(len>6*t-hmin[t]||len<t)return false; copy(C,C+n,cp); nc=n; B=b;
    int cnt[720]; memcpy(cnt,P.cnt,sizeof cnt); const bool*okl=P.okl; if(b)for(int k=0;k<840;k++)if(okl[k])for(int l=0;l<6;l++)cnt[circ[k][l]]++;
    int bx=-1; for(int c=0;c<720;c++)if(g[c]<0&&(bx<0||cnt[c]<cnt[bx]))bx=c;
    if(bx<0){ over=true; return false; }                // nothing left to cover: never seen, reported as open
    if(!cnt[bx])return false;
    memset(vis,0,sizeof vis); memset(gv,0,sizeof gv);
    for(int j=0;j<7;j++)for(int a=0;a<6;a++){ int p=circq[cof[bx][j]][a]; const uint16_t*R=RC[p]; int at=0; while(R[at]!=bx)at++; const int*co=&cost[size_t(p)*8];
      for(int l=at+1;l<=6;l++)if(co[l]<=slack){ s0=p; for(int x=0;x<l;x++){ vis[R[x]]=1; if(g[R[x]]>=0)gv[g[R[x]]]=1; } path.assign(1,{p,l}); bool win=rec(RQ[p][l-1],1,l,slack-co[l]);
        for(int x=0;x<l;x++){ vis[R[x]]=0; if(g[R[x]]>=0)gv[g[R[x]]]=0; } if(win)return true; if(over)return false; } }
    if(b)for(int j=0;j<7;j++){ int k=cof[bx][j]; if(!okl[k])continue; B12 D[24]; copy(C,C+n,D); int m2=n; if(!join(D,m2,Ci[k]))continue; lps.push_back(k); if(search(D,m2,b-1,depth+1))return true; lps.pop_back(); if(over)return false; }
    return false; }
  // again: same components, weights and rows_+loops as in the last run
  bool run(const B12*C,int n,int rows_,int loops,const int*w0,int Q0,u64 cp_,bool again=false){ ready=again; t=rows_; w=w0; Q=Q0; rows=0; cap=cp_; over=false; path.clear(); lps.clear(); return search(C,n,loops); }
};
