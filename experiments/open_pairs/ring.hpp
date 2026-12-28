// comp.hpp: one closed companion of t rows that meets every class of a set M exactly once, exactly one class of every
// component exactly once, and nothing else.  With weights w on M, at most 1 on every insertion circle, a row of weight u
// wastes 1-u, and all t rows together waste exactly t - w(M).  Rows that waste more are left out from the start.
struct Comp{
  int t=0,len=0; u64 nodes=0,cap=0; bool over=false; float w[720],left0=0; int8_t g[720]; uint8_t vis[720]; int gv[16]; float cost[NP][7]; vector<pair<int,int>> path; int s0=0;
  bool weights(int rounds,const float*w0){ float M[840]; int fr[720],nf=0; for(int c=0;c<720;c++)if(g[c]<0){fr[nf++]=c;w[c]=max(w0[c],1e-6f);}else w[c]=0; float s=0,bs=-1; static thread_local float bw[720];
    for(int it=0;it<rounds;it++){ for(int k=0;k<840;k++){M[k]=0;for(int l=0;l<6;l++)M[k]+=w[circ[k][l]];}
      s=0; for(int a=0;a<nf;a++){int c=fr[a];float m=0;for(int j=0;j<7;j++)m=max(m,M[cof[c][j]]);w[c]/=m;s+=w[c];} if(s>bs){bs=s;memcpy(bw,w,sizeof w);} if(s>float(t)+2e-3f)return false; }
    memcpy(w,bw,sizeof w); left0=float(t)+2e-3f-bs; return true; }
  bool rec(int q,int i,int n,float left){                 // q: last mark, i rows, n classes met
    if(over)return false; if(i==t){ if(n!=len)return false; for(int k=0;k<5;k++)if(j3[k][q]==s0)return true; return false; }
    for(int k=0;k<5;k++){ int p=j3[k][q],c=0; uint16_t*R=RC[p]; int cs=0; bool win=false;
      for(int l=1;l<=6;l++){ int x=R[l-1]; if(vis[x])break; if(g[x]>=0){ if(gv[g[x]])break; gv[g[x]]=1; } vis[x]=1; cs=l; 
        if(cost[p][l]<=left&&n+l+6*(t-i-1)>=len&&n+l+(t-i-1)<=len){ if(++nodes>cap){over=true;break;} path.push_back({p,l}); if(rec(RQ[p][l-1],i+1,n+l,left-cost[p][l])){win=true;break;} path.pop_back(); if(over)break; } }
      for(int l=0;l<cs;l++){ vis[R[l]]=0; if(g[R[l]]>=0)gv[g[R[l]]]=0; } (void)c; if(win)return true; if(over)return false; }
    return false; }
  bool run(const B12*comp,int nc,int rows,const float*w0,int rounds){ t=rows; nodes=0; over=false; path.clear(); int m=0; memset(vis,0,sizeof vis); memset(gv,0,sizeof gv);
    for(int c=0;c<720;c++){ g[c]=-1; for(int k=0;k<nc;k++)if(comp[k].w[c>>6]>>(c&63)&1)g[c]=int8_t(k); m+=g[c]<0; } len=m+nc; if(len>6*t)return false; if(!weights(rounds,w0))return false;
    int cnt[720]{}; for(int p=0;p<NP;p++){ float u=0; int seen=0; bool ok=true; cost[p][0]=9; for(int l=1;l<=6;l++){ int x=RC[p][l-1]; if(g[x]>=0){ if(seen>>g[x]&1)ok=false; seen|=1<<g[x]; } u+=w[x]; cost[p][l]=ok?max(0.f,1-u-1e-5f):9; if(cost[p][l]<=left0)for(int j=0;j<l;j++)cnt[RC[p][j]]++; } }
    int bx=-1; for(int c=0;c<720;c++)if(g[c]<0&&(bx<0||cnt[c]<cnt[bx]))bx=c; if(!cnt[bx])return false; starts=cnt[bx];
    for(int p=0;p<NP;p++)for(int l=1;l<=6;l++)if(cost[p][l]<=left0){ bool in=false; for(int j=0;j<l;j++)in|=RC[p][j]==bx; if(!in)continue; s0=p; bool win;
      for(int j=0;j<l;j++){int x=RC[p][j];vis[x]=1;if(g[x]>=0)gv[g[x]]=1;} path.assign(1,{p,l}); win=rec(RQ[p][l-1],1,l,left0-cost[p][l]); for(int j=0;j<l;j++){int x=RC[p][j];vis[x]=0;if(g[x]>=0)gv[g[x]]=0;} if(win)return true; if(over)return false; }
    return false; }
  int starts=0;
};
