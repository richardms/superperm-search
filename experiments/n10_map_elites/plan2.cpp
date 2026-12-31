// Plans of Pantone-type words for any n (K=n-2 letters), invariant under a relabelling group; swap-and-reclose (worm) annealing.
// Cost Q + A*T, T = connected pieces of the graph (overlap words, slices): slices sharing a K-1 letter overlap join for nothing.
// Every row carries K-1 places of the inserted letter and maps them to the next row by pi_v. Two starts that differ only in the
// order of their last two letters share all their overlap words. A loop without a row, and a row of K-1, add one piece each.
// usage: plan K GROUPFILE|- START|- A T0 T1 MOVES SEED OUT [weight of a loop without a row, in pieces]      GROUPFILE: one permutation (K digits) per line, all elements
#include <bits/stdc++.h>
using namespace std; typedef array<int8_t,8> P; typedef uint64_t u64;
static u64 s0=1,s1=2; static inline u64 rn(){u64 a=s0,b=s1;s0=b;a^=a<<23;s1=a^b^(a>>17)^(b>>26);return s1+b;}
static inline double ur(){return (rn()>>11)*0x1p-53;} static inline int ri(int n){return (rn()>>32)*(u64)n>>32;}
int K,RW=1,RWS=511; vector<P> S; vector<int> code2;
int idx(const P&p){int r=0;for(int i=0;i<K;i++){int c=0;for(int j=i+1;j<K;j++)c+=p[j]<p[i];r=r*(K-i)+c;}return r;}
P gstep(const P&x,int v){P y{};int m=0;if(v==K){for(int i=1;i<K-1;i++)y[m++]=x[i];y[m++]=x[0];y[m++]=x[K-1];}
 else{for(int i=v+1;i<K;i++)y[m++]=x[i];for(int i=0;i<v-1;i++)y[m++]=x[i];y[m++]=x[v];y[m++]=x[v-1];}return y;}
int loopof(const P&x){int z=0;while(x[z])z++;P y{};for(int i=0;i<K;i++)y[i]=x[(z+i)%K];return idx(y);}
int main(int c,char**a){
 K=atoi(a[1]);if(c>12){RWS=0;for(char*q=a[12];*q;q++)RWS|=1<<(*q-48);}if(c>10)RW=atoi(a[10]);double A=atof(a[4]),T0=atof(a[5]),T1=atof(a[6]);double MV=atof(a[7]);s0=atoi(a[8])*0x9E3779B97F4A7C15ull+1;s1=~s0*0xD1B54A32D192ED03ull|1;for(int i=0;i<20;i++)rn();
 P p{};for(int i=0;i<K;i++)p[i]=i;do S.push_back(p);while(next_permutation(p.begin(),p.begin()+K));int N=S.size();
 vector<P> H;{P e{};for(int i=0;i<K;i++)e[i]=i;if(string(a[2])=="-")H={e};else{ifstream f(a[2]);string l;while(f>>l){P q{};for(int i=0;i<K;i++)q[i]=l[i]-'0';H.push_back(q);}}
  auto it=find(H.begin(),H.end(),e);swap(*H.begin(),*it);}
 int h=H.size();map<int,int> hid;for(int i=0;i<h;i++)hid[idx(H[i])]=i;
 vector<int> mul(h*h);for(int i=0;i<h;i++)for(int j=0;j<h;j++){P q{};for(int k=0;k<K;k++)q[k]=H[i][H[j][k]];mul[i*h+j]=hid.at(idx(q));}
 vector<int> ord(h);for(int i=0;i<h;i++){int o=1,q=i;while(q){q=mul[q*h+i];o++;}ord[i]=o;}
 vector<int> rep(N,-1),ge(N),reps,lp0(N);for(int i=0;i<N;i++)lp0[i]=loopof(S[i]);
 vector<char> good;vector<int> LP;map<int,int> lid;int bad=0;set<int> badl;
 for(int i=0;i<N;i++)if(rep[i]<0){set<int> ls;int mn=1e9;for(int g=0;g<h;g++){P q{};for(int k=0;k<K;k++)q[k]=H[g][S[i][k]];int j=idx(q);rep[j]=reps.size();ge[j]=g;ls.insert(lp0[j]);mn=min(mn,lp0[j]);}
  bool ok=(int)ls.size()==h;good.push_back(ok);if(ok){if(!lid.count(mn)){int z=lid.size();lid[mn]=z;}LP.push_back(lid[mn]);}else{LP.push_back(-1);badl.insert(ls.begin(),ls.end());}reps.push_back(i);}
 bad=badl.size();int R=reps.size(),L=lid.size();vector<int> G(R*(K+1),-1),V(R*(K+1),0);vector<vector<int>> lst(L);
 for(int r=0;r<R;r++)if(good[r]){lst[LP[r]].push_back(r);for(int v=1;v<=K;v++){int y=idx(gstep(S[reps[r]],v));if(good[rep[y]]){G[r*(K+1)+v]=rep[y];V[r*(K+1)+v]=ge[y];}}P q=S[reps[r]];swap(q[K-1],q[K-2]);int y=idx(q);if(good[rep[y]]){G[r*(K+1)]=rep[y];V[r*(K+1)]=ge[y];}}
 vector<int> at(L,-1),val(L,0),pre(R,-1);
 if(string(a[3])!="-"){ifstream f(a[3]);string l;int v;while(f>>l>>v)if(v){P q{};for(int i=0;i<K;i++)q[i]=l[i]-'0';int r=rep[idx(q)];if(!good[r])continue;at[LP[r]]=r;val[LP[r]]=v;}
  for(int l=0;l<L;l++)if(at[l]>=0){int y=G[at[l]*(K+1)+val[l]];if(y<0||at[LP[y]]!=y||pre[y]>=0){puts("start does not fit the group");return 1;}pre[y]=at[l];}}
 struct J{int k,i,o;};vector<J> jr;auto sa=[&](int i,int x){jr.push_back({0,i,at[i]});at[i]=x;};auto sv=[&](int i,int x){jr.push_back({1,i,val[i]});val[i]=x;};auto sp=[&](int i,int x){jr.push_back({2,i,pre[i]});pre[i]=x;};
 vector<int> mark(L,0);int tk=0;vector<int> path;int M=K-1;typedef array<int8_t,8> Q8;
 vector<Q8> PI(K+1);for(int v=0;v<=K;v++)for(int j=0;j<M;j++){int r;if(v==0)r=j;else if(v==K)r=j?j-1:M-1;else if(j<v)r=j+M-v;else if(j==v)r=M-1-v;else r=j-v-1;PI[v][j]=r;}
 vector<int> inv(h);for(int i=0;i<h;i++)for(int j=0;j<h;j++)if(mul[i*h+j]==0)inv[i]=j;
 vector<int> pa(L);vector<Q8> pb(L),pi(L);vector<int> uf(h*M);
 auto walk=[&](int l){if(at[l]<0){mark[l]=tk;path.push_back(l);return h*RW;}
  int nc=h*M,ex=0;for(int i=0;i<nc;i++)uf[i]=i;auto fd=[&](int i){while(uf[i]!=i)i=uf[i]=uf[uf[i]];return i;};
  size_t z=path.size();mark[l]=tk;path.push_back(l);pa[l]=0;for(int j=0;j<M;j++)pb[l][j]=pi[l][j]=j;
  for(;z<path.size();z++){int q=path[z],x=at[q];if(val[q]==M)ex+=h;
   for(int k=0;k<2;k++){int e=x*(K+1)+(k?0:val[q]);int y=G[e];if(y<0)continue;int w=LP[y];if(at[w]!=y)continue;const Q8&f=PI[k?0:val[q]];int g=mul[pa[q]*h+V[e]];
    if(mark[w]!=tk){mark[w]=tk;path.push_back(w);pa[w]=g;for(int j=0;j<M;j++){int8_t t=f[pb[q][j]];pb[w][j]=t;pi[w][t]=j;}}
    else if(nc>1){int d=mul[g*h+inv[pa[w]]];for(int j=0;j<M;j++){int j2=pi[w][f[pb[q][j]]];if(d||j2!=j)for(int g0=0;g0<h;g0++){int a=fd(g0*M+j),b=fd(mul[g0*h+d]*M+j2);if(a!=b){uf[a]=b;nc--;}}}}}}
  return nc+ex;};
 vector<int> cy(L),ct(L);long T=bad,Q=0;tk++;int ncy=0;for(int l=0;l<L;l++){if(at[l]>=0)Q+=h*(K-val[l]);if(mark[l]!=tk){path.clear();int t=walk(l);T+=t;for(int q:path)cy[q]=ncy;ct[ncy++]=t;}}
 vector<int> freeid;for(int i=ncy;i<L;i++)freeid.push_back(i);

 // reversal: state s -> g0 * s(5,4,3,2,1,0,6,7); swaps in-end and out-end. argument 11: g0 or -
 vector<int> rho(R,-1);bool rev=c>11&&string(a[11])!="-";
 if(rev){string g0=a[11];int sg[8]={5,4,3,2,1,0,6,7};if(K!=8){for(int i=0;i<K-2;i++)sg[i]=K-3-i;sg[K-2]=K-2;sg[K-1]=K-1;}
  for(int i=0;i<N;i++){P q{};for(int k=0;k<K;k++)q[k]=g0[S[i][sg[k]]]-'0';int r=rep[idx(q)];if(rho[rep[i]]>=0&&rho[rep[i]]!=r){puts("reversal does not fit the group");return 1;}rho[rep[i]]=r;}
  for(int r=0;r<R;r++)if(rho[rho[r]]!=r){puts("reversal is no involution");return 1;}
  for(int l=0;l<L;l++)if(at[l]>=0){int y=rho[G[at[l]*(K+1)+val[l]]];if(at[LP[y]]!=y||val[LP[y]]!=val[l]){puts("start is not symmetric under the reversal");return 1;}}}
 long bQ=Q,bT=T;double best=Q+A*T;auto bat=at,bval=val;long acc=0,clo=0;auto t0=chrono::steady_clock::now();
 double hs=pow(h*(rev?2:1),.7);
 vector<int> dt;auto hasout=[&](int x){return at[LP[x]]==x;};
 auto rem1=[&](int x){int l=LP[x];int y=G[x*(K+1)+val[l]];sa(l,-1);sv(l,0);sp(y,-1);dt.push_back(x);dt.push_back(y);};
 auto remv=[&](int x){int l=LP[x];int y=G[x*(K+1)+val[l]];rem1(x);if(rev){int z=rho[y];if(z!=x)rem1(z);}};
 auto add1=[&](int x,int v,int y){sa(LP[x],x);sv(LP[x],v);sp(y,x);dt.push_back(x);dt.push_back(y);};
 auto addv=[&](int x,int v){int y=G[x*(K+1)+v];if(y<0)return false;int z=-1;if(rev){z=rho[y];if(!good[z]||!good[rho[x]])return false;if(z!=x&&LP[z]==LP[x])return false;}
  if(at[LP[x]]>=0)remv(at[LP[x]]);if(pre[y]>=0)remv(pre[y]);if(z>=0&&z!=x){if(at[LP[z]]>=0)remv(at[LP[z]]);if(pre[rho[x]]>=0)remv(pre[rho[x]]);}
  add1(x,v,y);if(z>=0&&z!=x)add1(z,v,rho[x]);return true;};
 double ex[9];
 for(double it=0;it<MV;it++){double Tm=hs*T0*pow(T1/T0,it/MV);jr.clear();dt.clear();
  int tl[64],hd[64],nt=0,nh=0;double tb=.5+1.5*ur();bool ok=false;for(int z=1;z<=K;z++)ex[z]=(RWS>>z&1)?exp(-(K-z)/tb):0;
  if(ur()<.3){int l=ri(L);int x=lst[l][ri(lst[l].size())];double tot=0,w[9];for(int u=1;u<=K;u++)tot+=w[u]=G[x*(K+1)+u]>=0?ex[u]:0;double r=ur()*tot;int v=0;for(int u=K;u>=1;u--){r-=w[u];if(r<=0){v=u;break;}}if(!v||(at[l]==x&&val[l]==v)||!addv(x,v)){for(int z=jr.size();z--;){auto&q=jr[z];(q.k==0?at:q.k==1?val:pre)[q.i]=q.o;}continue;}}
  else{int l=ri(L);if(at[l]<0)continue;remv(at[l]);}
  int cap=rev?8:5;
  for(int st=0;st<40;st++){sort(dt.begin(),dt.end());dt.erase(unique(dt.begin(),dt.end()),dt.end());nt=nh=0;size_t kk=0;for(int x:dt){bool i=pre[x]>=0,o=hasout(x);if(i!=o){if(i)tl[nt++]=x;else hd[nh++]=x;dt[kk++]=x;if(nt>60||nh>60)break;}}
   if(nt>cap)break;dt.resize(kk);if(!nt){ok=true;break;}
   if(ur()<.25){remv(hd[ri(nh)]);continue;}
   int x=tl[ri(nt)],v=0;double w[9],tot=0;for(int u=1;u<=K;u++){int y=G[x*(K+1)+u];w[u]=y>=0?ex[u]:0;for(int q=0;q<nh;q++)if(hd[q]==y)w[u]*=6;tot+=w[u];}
   double r=ur()*tot;for(int u=K;u>=1;u--){r-=w[u];if(r<=0){v=u;break;}}
   if(v)addv(x,v);}
  auto undo=[&]{for(int z=jr.size();z--;){auto&q=jr[z];(q.k==0?at:q.k==1?val:pre)[q.i]=q.o;}};
  if(!ok){undo();continue;}clo++;
  // first old value of each touched loop
  static vector<int> tch;tch.clear();static vector<int> seen;seen.resize(L,0);static int sk=0;sk++;long dQ=0;
  static vector<int> oat,ov;oat.resize(L);ov.resize(L);
  for(auto&q:jr)if(q.k<2){if(seen[q.i]!=sk){seen[q.i]=sk;tch.push_back(q.i);oat[q.i]=at[q.i];ov[q.i]=val[q.i];oat[q.i]=-2;ov[q.i]=-2;}
   if(q.k==0&&oat[q.i]==-2)oat[q.i]=q.o;if(q.k==1&&ov[q.i]==-2)ov[q.i]=q.o;}
  bool ch=false;for(int l:tch){int oa=oat[l]==-2?at[l]:oat[l],oo=ov[l]==-2?val[l]:ov[l];if(oa!=at[l]||oo!=val[l])ch=true;if(oa>=0)dQ-=K-oo;if(at[l]>=0)dQ+=K-val[l];}
  if(!ch)continue;dQ*=h;
  {int m=tch.size();for(int i=0;i<m;i++){int l=tch[i];for(int o:{oat[l]==-2?at[l]:oat[l],at[l]})if(o>=0){int y=G[o*(K+1)];if(y>=0&&at[LP[y]]==y&&seen[LP[y]]!=sk){seen[LP[y]]=sk;tch.push_back(LP[y]);}}}}
  long oT=0;static vector<int> oid;oid.clear();for(int l:tch){int z=cy[l];if(find(oid.begin(),oid.end(),z)==oid.end()){oid.push_back(z);oT+=ct[z];}}
  double lim=-Tm*log(ur()+1e-300);if(dQ+A*(1-oT)>lim){undo();continue;}
  tk++;static vector<pair<int,int>> nw;nw.clear();path.clear();long nT=0;for(int l:tch)if(mark[l]!=tk){int t=walk(l);nT+=t;nw.push_back({t,(int)path.size()});}
  if(dQ+A*(nT-oT)>lim){undo();continue;}
  acc++;for(int z:oid)freeid.push_back(z);int b=0;for(auto&w:nw){int z=freeid.back();freeid.pop_back();ct[z]=w.first;for(;b<w.second;b++)cy[path[b]]=z;}
  Q+=dQ;T+=nT-oT;if(Q+A*T<best-1e-9){best=Q+A*T;bQ=Q;bT=T;bat=at;bval=val;}
 }
 // expand and write
 ofstream f(a[9]);set<int> have;for(int l=0;l<L;l++)if(bat[l]>=0)for(auto&g:H){string s;P q{};for(int k=0;k<K;k++){q[k]=g[S[reps[bat[l]]][k]];s+=char('0'+q[k]);}f<<s<<" "<<bval[l]<<"\n";have.insert(lp0[idx(q)]);}
 for(int i=0;i<N;i++)if(!have.count(lp0[i])){have.insert(lp0[i]);string s;for(int k=0;k<K;k++)s+=char('0'+S[i][k]);f<<s<<" 0\n";}
 double sec=chrono::duration<double>(chrono::steady_clock::now()-t0).count();
 printf("h %d L %d bad %d Q %ld T %ld Q+T %ld cost %.1f closed %.2f acc %ld  %.0f moves/s\n",h,L,bad,bQ,bT,bQ+bT,best,clo/MV,acc,MV/sec);}
