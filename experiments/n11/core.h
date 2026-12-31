// Annealing on a plan (K=8, n=10) with a list of small swaps (templates). Cost Q + A*T + B*(loops without a row).
// usage: swap START TEMPLATES A B T0 T1 SECONDS SEED OUTPREFIX [CYCLES] ; prints best Q+T and saves plans with Q+T(+rowless) at each new best
#include <bits/stdc++.h>
using namespace std; typedef array<int8_t,9> P; typedef unsigned long long u64; const int K=9,M=8,N=362880,L=40320;
static u64 s0,s1; static inline u64 rn(){u64 a=s0,b=s1;s0=b;a^=a<<23;s1=a^b^(a>>17)^(b>>26);return s1+b;}
static inline double ur(){return (rn()>>11)*0x1p-53;} static inline int ri(int n){return (rn()>>32)*(u64)n>>32;}
P S[N]; int G[N][10],LP[N]; static const int F[9]={40320,5040,720,120,24,6,2,1,1};
static inline int idx(const int8_t*p){unsigned u=0;int r=0;for(int i=0;i<K;i++){int c=p[i];r+=(c-__builtin_popcount(u&((1u<<c)-1)))*F[i];u|=1u<<c;}return r;}
P gstep(const P&x,int v){P y{};int m=0;if(v==K){for(int i=1;i<K-1;i++)y[m++]=x[i];y[m++]=x[0];y[m++]=x[K-1];}
 else{for(int i=v+1;i<K;i++)y[m++]=x[i];for(int i=0;i<v-1;i++)y[m++]=x[i];y[m++]=x[v];y[m++]=x[v-1];}return y;}
struct R{P a;int v;P b;int u;}; struct T_{vector<R> r;int dq,dr;};
int at[L],val[L],mk[L],tk=0,pt[L]; int8_t PI[10][8]; uint8_t pb[L][8],pi_[L][8]; int cy[L];
int stateT(int*rl){ // pieces, all plan
 int T=0;tk++;*rl=0;static int q[L];for(int l0=0;l0<L;l0++)if(mk[l0]!=tk){if(at[l0]<0){mk[l0]=tk;T++;++*rl;continue;}
  int nc=M,uf[M];for(int i=0;i<M;i++)uf[i]=i;int b=0,e=0;q[e++]=l0;mk[l0]=tk;for(int j=0;j<8;j++)pb[l0][j]=pi_[l0][j]=j;
  while(b<e){int l=q[b++],x=at[l],v=val[l];if(v==M)T++;for(int k=0;k<2;k++){int y=G[x][k?0:v],w=LP[y];if(at[w]!=y)continue;const int8_t*f=PI[k?0:v];
    if(mk[w]!=tk){mk[w]=tk;q[e++]=w;for(int j=0;j<M;j++){int t=f[pb[l][j]];pb[w][j]=t;pi_[w][t]=j;}}
    else if(nc>1)for(int j=0;j<M;j++){int a=pi_[w][f[pb[l][j]]],c=j;while(uf[a]!=a)a=uf[a];while(uf[c]!=c)c=uf[c];if(a!=c){uf[a]=c;nc--;}}}}
  T+=nc;}
 return T;}

// fast count of pieces after a change of few loops: walks are cut at the changed loops and at loops whose start has its partner
int W,gp[L],atg[L],wk[L],wb[L+1],wT[L],nS,SP[L],exT;uint8_t Pf[L][8],Pi[L][8],Cw[L][8];int li[L];
void build(){W=0;exT=0;int g=0;static int m2[L],t2=0;t2++;nS=0;for(int l0=0;l0<L;l0++)if(m2[l0]!=t2){m2[l0]=t2;if(at[l0]<0){exT++;gp[l0]=-1;continue;}
  wb[W]=g;int l=l0;uint8_t c[8];for(int j=0;j<M;j++)c[j]=j;for(;;){m2[l]=t2;gp[l]=g;atg[g]=l;wk[l]=W;for(int j=0;j<M;j++){Pf[l][j]=c[j];Pi[l][c[j]]=j;}int v=val[l];if(v==M)exT++;int p=G[at[l]][0];if(at[LP[p]]==p)SP[nS++]=g;
   for(int j=0;j<M;j++)c[j]=PI[v][c[j]];g++;l=LP[G[at[l]][v]];if(l==l0)break;}
  for(int j=0;j<M;j++)Cw[W][j]=c[j];int se=0,n=0;for(int j=0;j<M;j++)if(!(se>>j&1)){n++;int q=j;while(!(se>>q&1)){se|=1<<q;q=c[q];}}wT[W]=n;W++;}
 wb[W]=g;}
int fastT(int n,const int*sl,const int*oa,const int*ov){ // at,val already new
 int ex[1024],ne=0,T=exT;static int mt[L],mtk=0;mtk++;
 for(int i=0;i<n;i++){int l=sl[i];mt[l]=mtk;if(oa[i]>=0){ex[ne++]=gp[l];ex[ne++]=gp[LP[G[oa[i]][ov[i]]]];if(ov[i]==M)T--;}else T--;}
 for(int i=0;i<n;i++){int l=sl[i];if(at[l]<0){T++;continue;}if(val[l]==M)T++;int p=G[at[l]][0],q=LP[p];if(at[q]==p&&gp[q]>=0)ex[ne++]=gp[q];}
 sort(ex,ex+ne);ne=unique(ex,ex+ne)-ex;static int nd[L];int m=0;{int i=0,j=0;while(i<nS||j<ne){int a=i<nS?SP[i]:1<<30,b=j<ne?ex[j]:1<<30;int z=min(a,b);nd[m++]=atg[z];if(a==z)i++;if(b==z)j++;}}
 int m0=m;for(int i=0;i<n;i++)if(oa[i]<0&&at[sl[i]]>=0)nd[m++]=sl[i];
 for(int i=0;i<m;i++)li[nd[i]]=i;static int uf[M*L];for(int i=0;i<M*m;i++)uf[i]=i;int cnt=0;for(int i=0;i<m;i++)if(at[nd[i]]>=0)cnt+=M;
 auto uni=[&](int a,int b){while(uf[a]!=a)a=uf[a]=uf[uf[a]];while(uf[b]!=b)b=uf[b]=uf[uf[b]];if(a!=b){uf[a]=b;cnt--;}};
 int i=0;static int wm[L],wt=0;wt++;while(i<m0){int w=wk[nd[i]],j=i;while(j<m0&&wk[nd[j]]==w)j++;wm[w]=wt;T-=wT[w];
  for(int k=i;k<j;k++){int a=nd[k];if(mt[a]==mtk)continue;bool wr=k+1==j;int b=nd[wr?i:k+1];for(int t=0;t<M;t++){int u=Pi[a][t];if(wr)u=Cw[w][u];uni(M*k+t,M*(wr?i:k+1)+Pf[b][u]);}}
  i=j;}
 for(int w=0;w<W;w++)T+=wT[w];
 for(int i=0;i<n;i++){int l=sl[i];if(at[l]<0)continue;int y=LP[G[at[l]][val[l]]];int a=li[l],b=li[y];for(int t=0;t<M;t++)uni(M*a+t,M*b+PI[val[l]][t]);}
 for(int i=0;i<m;i++){int l=nd[i];if(at[l]<0)continue;int p=G[at[l]][0],q=LP[p];if(at[q]==p&&at[l]<p)for(int t=0;t<M;t++)uni(M*i+t,M*li[q]+t);}
 return T+cnt;}
void save(const string&f){ofstream o(f);vector<char> h(L,0);for(int l=0;l<L;l++)if(at[l]>=0){for(int k=0;k<K;k++)o<<char('0'+S[at[l]][k]);o<<" "<<val[l]<<"\n";}
 for(int i=0;i<N;i++)if(at[LP[i]]<0&&!h[LP[i]]){h[LP[i]]=1;for(int k=0;k<K;k++)o<<char('0'+S[i][k]);o<<" 0\n";}}
vector<vector<T_>> tp;
void init(const char*plan,const char*tplf){ P p;for(int i=0;i<K;i++)p[i]=i;int m=0;do S[m++]=p;while(next_permutation(p.begin(),p.end()));
 {map<int,int> id;for(int i=0;i<N;i++){int z=0;while(S[i][z])z++;P y;for(int k=0;k<K;k++)y[k]=S[i][(z+k)%K];int j=idx(y.data());if(!id.count(j)){int q=id.size();id[j]=q;}LP[i]=id[j];}}
 for(int i=0;i<N;i++){for(int v=1;v<=K;v++)G[i][v]=idx(gstep(S[i],v).data());P y=S[i];swap(y[K-2],y[K-1]);G[i][0]=idx(y.data());}
 for(int v=0;v<=K;v++)for(int j=0;j<M;j++)PI[v][j]=v==0?j:v==K?(j?j-1:M-1):j<v?j+M-v:j==v?M-1-v:j-v-1;
 fill(at,at+L,-1);{ifstream f(plan);string s;int v;while(f>>s>>v)if(v){for(int k=0;k<K;k++)p[k]=s[k]-'0';int i=idx(p.data());at[LP[i]]=i;val[LP[i]]=v;}}
 tp.assign(K+1,{});{ifstream f(tplf);string s;while(getline(f,s)){istringstream z(s);string w;T_ t;t.dq=t.dr=0;while(z>>w){R r;for(int k=0;k<K;k++)r.a[k]=w[k]-'0',r.b[k]=w[K+1+k]-'0';r.v=w[K]-'0';r.u=w[2*K+1]-'0';t.dq+=(r.u?K-r.u:0)-(r.v?K-r.v:0);t.dr+=(r.u==0)-(r.v==0);t.r.push_back(r);}tp[t.r[0].v].push_back(t);}}
}
