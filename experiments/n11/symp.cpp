// Plans of Pantone-type words for any n (K=n-2 letters), invariant under a relabelling group; swap-and-reclose (worm) annealing.
// Cost Q + A*T, T = connected pieces of the graph (overlap words, slices): slices sharing a K-1 letter overlap join for nothing.
// Every row carries K-1 places of the inserted letter and maps them to the next row by pi_v. Two starts that differ only in the
// order of their last two letters share all their overlap words. A loop without a row, and a row of K-1, add one piece each.
// usage: plan K GROUPFILE|- START|- A T0 T1 MOVES SEED OUT [weight of a loop without a row, in pieces]      GROUPFILE: one permutation (K digits) per line, all elements
#include <bits/stdc++.h>
using namespace std; typedef array<int8_t,9> P; typedef uint64_t u64;
static u64 s0=1,s1=2; static inline u64 rn(){u64 a=s0,b=s1;s0=b;a^=a<<23;s1=a^b^(a>>17)^(b>>26);return s1+b;}
static inline double ur(){return (rn()>>11)*0x1p-53;} static inline int ri(int n){return (rn()>>32)*(u64)n>>32;}
int K,RW=1,RWS=1023; vector<P> S; vector<int> code2;
int idx(const P&p){int r=0;for(int i=0;i<K;i++){int c=0;for(int j=i+1;j<K;j++)c+=p[j]<p[i];r=r*(K-i)+c;}return r;}
P gstep(const P&x,int v){P y{};int m=0;if(v==K){for(int i=1;i<K-1;i++)y[m++]=x[i];y[m++]=x[0];y[m++]=x[K-1];}
 else{for(int i=v+1;i<K;i++)y[m++]=x[i];for(int i=0;i<v-1;i++)y[m++]=x[i];y[m++]=x[v];y[m++]=x[v-1];}return y;}
int loopof(const P&x){int z=0;while(x[z])z++;P y{};for(int i=0;i<K;i++)y[i]=x[(z+i)%K];return idx(y);}
int main(int c,char**a){
 K=atoi(a[1]);if(c>12){RWS=511*2+1;if(0)for(char*q=a[12];*q;q++)RWS|=1<<(*q-48);}if(c>10)RW=atoi(a[10]);double A=atof(a[4]),T0=atof(a[5]),T1=atof(a[6]);double MV=atof(a[7]);s0=atoi(a[8])*0x9E3779B97F4A7C15ull+1;s1=~s0*0xD1B54A32D192ED03ull|1;for(int i=0;i<20;i++)rn();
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
 // parts: walks of the full plan joined by free exchanges (templates of argument 12)
 struct TR{int8_t p[9];int v;};vector<vector<TR>> TP;{ifstream f(a[12]);string l;while(getline(f,l)){istringstream z(l);string w;vector<TR> r;int dq=0;while(z>>w){TR q;for(int k=0;k<K;k++)q.p[k]=w[k]-'0';q.v=w[K]-'0';dq+=q.v-(w[2*K+1]-'0');r.push_back(q);}if(dq==0&&r.size()<=8)TP.push_back(r);}}
 vector<vector<array<int,2>>> TS(TP.size());for(size_t t=0;t<TP.size();t++){int m=TP[t].size();TS[t].resize(R*m);for(int r=0;r<R;r++)for(int i=0;i<m;i++){P q{};for(int k=0;k<K;k++)q[k]=S[reps[r]][TP[t][i].p[k]];int j=idx(q);TS[t][r*m+i]={rep[j],ge[j]};}}
 vector<int> cl(L),of(L),uu;int nwalk=0;
 auto parts=[&]()->long{int nc=0,rl=0;fill(cl.begin(),cl.end(),-1);static vector<int> hol;hol.clear();for(int l0=0;l0<L;l0++)if(cl[l0]<0){if(at[l0]<0){rl++;continue;}int l=l0,g=0;do{cl[l]=nc;of[l]=inv[g];int e=at[l]*(K+1)+val[l];g=mul[g*h+V[e]];l=LP[G[e]];}while(l!=l0);hol.push_back(g);nc++;}
  uu.resize(nc*h);long n=nc*h;for(int i=0;i<nc*h;i++)uu[i]=i;auto fd=[&](int i){while(uu[i]!=i)i=uu[i]=uu[uu[i]];return i;};
  for(int c=0;c<nc;c++)if(hol[c])for(int g=0;g<h;g++){int a=fd(c*h+g),b=fd(c*h+mul[g*h+hol[c]]);if(a!=b){uu[a]=b;n--;}}nwalk=n;
  for(size_t t=0;t<TP.size();t++){int m=TP[t].size();for(int l=0;l<L;l++){if(at[l]<0||val[l]!=TP[t][0].v)continue;auto*s=&TS[t][at[l]*m];bool ok=true;for(int i=1;i<m&&ok;i++){int r=s[i][0];ok=LP[r]>=0&&at[LP[r]]==r&&val[LP[r]]==TP[t][i].v;}if(!ok)continue;
    int c0=cl[l],o0=mul[s[0][1]*h+of[l]];for(int i=1;i<m;i++){int l1=LP[s[i][0]],c1=cl[l1],o1=mul[s[i][1]*h+of[l1]];if(c1==c0&&o1==o0)continue;for(int g=0;g<h;g++){int a=fd(c0*h+mul[g*h+o0]),b=fd(c1*h+mul[g*h+o1]);if(a==b){if(g==0&&0)break;continue;}uu[a]=b;n--;}}}}
  return n+(long)rl*h;};
 long T=0,Q=0;for(int l=0;l<L;l++)if(at[l]>=0)Q+=h*(K-val[l]);T=parts();printf("start Q %ld walks %d parts %ld\n",Q,nwalk,T);double LIM=c>13?atof(a[13]):0;set<size_t> hs_;int ns=0;
 auto dump=[&](const string&fn){ofstream f(fn);set<int> have;for(int l=0;l<L;l++)if(at[l]>=0)for(auto&g:H){string s;P q{};for(int k=0;k<K;k++){q[k]=g[S[reps[at[l]]][k]];s+=char('0'+q[k]);}f<<s<<" "<<val[l]<<"\n";have.insert(lp0[idx(q)]);}for(int i=0;i<N;i++)if(!have.count(lp0[i])){have.insert(lp0[i]);for(int k=0;k<K;k++)f<<char('0'+S[i][k]);f<<" 0\n";}};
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
 double ex[10];
 for(double it=0;it<MV;it++){double Tm=hs*T0*pow(T1/T0,it/MV);jr.clear();dt.clear();
  int tl[64],hd[64],nt=0,nh=0;double tb=.5+1.5*ur();bool ok=false;for(int z=1;z<=K;z++)ex[z]=(RWS>>z&1)?exp(-(K-z)/tb):0;
  if(ur()<.3){int l=ri(L);int x=lst[l][ri(lst[l].size())];double tot=0,w[10];for(int u=1;u<=K;u++)tot+=w[u]=G[x*(K+1)+u]>=0?ex[u]:0;double r=ur()*tot;int v=0;for(int u=K;u>=1;u--){r-=w[u];if(r<=0){v=u;break;}}if(!v||(at[l]==x&&val[l]==v)||!addv(x,v)){for(int z=jr.size();z--;){auto&q=jr[z];(q.k==0?at:q.k==1?val:pre)[q.i]=q.o;}continue;}}
  else{int l=ri(L);if(at[l]<0)continue;remv(at[l]);}
  int cap=rev?8:5;
  for(int st=0;st<40;st++){sort(dt.begin(),dt.end());dt.erase(unique(dt.begin(),dt.end()),dt.end());nt=nh=0;size_t kk=0;for(int x:dt){bool i=pre[x]>=0,o=hasout(x);if(i!=o){if(i)tl[nt++]=x;else hd[nh++]=x;dt[kk++]=x;if(nt>60||nh>60)break;}}
   if(nt>cap)break;dt.resize(kk);if(!nt){ok=true;break;}
   if(ur()<.25){remv(hd[ri(nh)]);continue;}
   int x=tl[ri(nt)],v=0;double w[10],tot=0;for(int u=1;u<=K;u++){int y=G[x*(K+1)+u];w[u]=y>=0?ex[u]:0;for(int q=0;q<nh;q++)if(hd[q]==y)w[u]*=6;tot+=w[u];}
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
  double lim=-Tm*log(ur()+1e-300);if(dQ+A*(1-T)>lim){undo();continue;}
  long nT=parts();if(dQ+A*(nT-T)>lim){undo();continue;}acc++;Q+=dQ;T=nT;
  if(Q+A*T<LIM&&ns<200){size_t z=0;for(int l=0;l<L;l++)z=z*1000003+at[l]*11+val[l];if(hs_.insert(z).second){dump(string(a[9])+"_"+to_string(Q)+"_"+to_string(T)+"_"+to_string(ns++));printf("  low: Q %ld walks %d parts %ld score %.0f\n",Q,nwalk,T,Q+A*(T-1));fflush(stdout);}}
  if(Q+A*T<best-1e-9){best=Q+A*T;bQ=Q;bT=T;bat=at;bval=val;}
 }
 // expand and write
 ofstream f(a[9]);set<int> have;for(int l=0;l<L;l++)if(bat[l]>=0)for(auto&g:H){string s;P q{};for(int k=0;k<K;k++){q[k]=g[S[reps[bat[l]]][k]];s+=char('0'+q[k]);}f<<s<<" "<<bval[l]<<"\n";have.insert(lp0[idx(q)]);}
 for(int i=0;i<N;i++)if(!have.count(lp0[i])){have.insert(lp0[i]);string s;for(int k=0;k<K;k++)s+=char('0'+S[i][k]);f<<s<<" 0\n";}
 double sec=chrono::duration<double>(chrono::steady_clock::now()-t0).count();
 printf("h %d L %d bad %d Q %ld parts %ld Q+parts %ld cost %.1f closed %.2f acc %ld  %.0f moves/s\n",h,L,bad,bQ,bT,bQ+bT,best,clo/MV,acc,MV/sec);}
