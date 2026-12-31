// building blocks for a tiling under a group: closed walks of orbits, each loop orbit at most once. cyc GROUP MAXLEN RATIO(max (cost + PW*walks/h... )/len) PW OUT ALLOWEDROWS
// column: cost(units of h letters) walks len start word orbits
#include <bits/stdc++.h>
using namespace std;const int K=9;typedef array<int8_t,9> P;vector<P> S;int F[9]={40320,5040,720,120,24,6,2,1,1};
int idx(const P&p){unsigned u=0;int r=0;for(int i=0;i<K;i++){int c=p[i];r+=(c-__builtin_popcount(u&((1u<<c)-1)))*F[i];u|=1u<<c;}return r;}
P gstep(const P&x,int v){P y{};int m=0;if(v==K){for(int i=1;i<K-1;i++)y[m++]=x[i];y[m++]=x[0];y[m++]=x[K-1];}else{for(int i=v+1;i<K;i++)y[m++]=x[i];for(int i=0;i<v-1;i++)y[m++]=x[i];y[m++]=x[v];y[m++]=x[v-1];}return y;}
int h,R,L;vector<int> LP;vector<array<int,10>> G,V;vector<int> mul,ordr;int ML;double RT,PW;vector<int> rows;int w[64],used[4096];long cnt=0,nod=0;
struct C{double s;int c,w,len,st;string u;};map<vector<short>,C> D;int s0,cmax;vector<int> first;
double DL;vector<double> pi_;vector<vector<float>> B;long lim=1L<<60,NL=1L<<60;bool stop_=false;double t0_;
void rec(int r,int g,int n,int c,double rc){if(++nod>NL){stop_=true;return;}for(int v:rows){int c2=c+K-v;int y=G[r][v];double q=rc+K-v-pi_[LP[r]];int g2;if(y==s0){g2=mul[g*h+V[r][v]];int len=n+1;int W=h/ordr[g2];w[n]=v;if(q<=DL&&len>1){cnt++;vector<short> k;int z=s0;for(int i=0;i<len;i++){k.push_back(LP[z]);z=G[z][w[i]];}sort(k.begin(),k.end());auto it=D.find(k);double s=c2+PW*W/h;if(it==D.end()||s<it->second.s-1e-9){string u;for(int i=0;i<len;i++)u+=char('0'+w[i]);D[k]={s,c2,W,len,s0,u};}}continue;}
  if(n+1>=ML||y<s0||used[LP[y]]||q+B[ML-n-1][y]>DL)continue;if(v==9){int k=1;for(int i=n-1;i>=0&&w[i]==9;i--)k++;if(k>=8)continue;}
  w[n]=v;used[LP[y]]=1;rec(y,mul[g*h+V[r][v]],n+1,c2,q);used[LP[y]]=0;if(stop_)return;}}
int main(int c,char**a){vector<P> H;{ifstream f(a[1]);string l;while(f>>l){P q;for(int i=0;i<K;i++)q[i]=l[i]-'0';H.push_back(q);}}ML=atoi(a[2]);RT=atof(a[3]);PW=atof(a[4]);for(char*q=a[6];*q;q++)rows.push_back(*q-'0');int part=c>7?atoi(a[7]):0,parts=c>8?atoi(a[8]):1;
 P p;for(int i=0;i<K;i++)p[i]=i;P e=p;do S.push_back(p);while(next_permutation(p.begin(),p.end()));h=H.size();swap(*find(H.begin(),H.end(),e),H[0]);map<int,int> id;for(int i=0;i<h;i++)id[idx(H[i])]=i;mul.resize(h*h);for(int i=0;i<h;i++)for(int j=0;j<h;j++){P q;for(int k=0;k<K;k++)q[k]=H[i][H[j][k]];mul[i*h+j]=id.at(idx(q));}
 ordr.resize(h);for(int i=0;i<h;i++){int o=1,q=i;while(q){q=mul[q*h+i];o++;}ordr[i]=o;}
 int N=S.size();vector<int> rep(N,-1),ge(N),reps;auto lo=[&](const P&x){int z=0;while(x[z])z++;P y;for(int i=0;i<K;i++)y[i]=x[(z+i)%K];return idx(y);};map<int,int> lid;int bad=0;
 for(int i=0;i<N;i++)if(rep[i]<0){set<int> ls;for(int g=0;g<h;g++){P q;for(int k=0;k<K;k++)q[k]=H[g][S[i][k]];int j=idx(q);rep[j]=reps.size();ge[j]=g;ls.insert(lo(q));}if((int)ls.size()==h){int m=*ls.begin();if(!lid.count(m)){int z=lid.size();lid[m]=z;}LP.push_back(lid[m]);}else{LP.push_back(-1);bad++;}reps.push_back(i);}
 R=reps.size();L=lid.size();G.resize(R);V.resize(R);for(int r=0;r<R;r++)for(int v=1;v<=K;v++){int y=idx(gstep(S[reps[r]],v));G[r][v]=rep[y];V[r][v]=ge[y];}
 {ifstream f(a[4]);double z;while(f>>z)pi_.push_back(z);}DL=RT;PW=0;NL=atol(a[7]);vector<int> st;for(int r=0;r<R;r++)if(LP[r]>=0)st.push_back(r);B.assign(ML+1,vector<float>(R,1e9));int done=0;long NT=NL,nn=0;
 for(int z:st){s0=z;fill(B[0].begin(),B[0].end(),1e9f);B[0][s0]=0;bool any=false;for(int k=1;k<=ML;k++)for(int r=s0;r<R;r++){float b=r==s0?0:B[k-1][r];if(r!=s0||k==ML){float bb=r==s0?1e9f:b;double p=pi_[LP[r]];for(int v:rows){int y=G[r][v];if(y<s0||(y!=s0&&(LP[y]==LP[s0]||LP[y]==LP[r])))continue;float x=B[k-1][y]+(K-v)-p;if(x<bb)bb=x;}if(r==s0){any=bb<=DL;continue;}B[k][r]=bb;}else B[k][r]=0;}
  if(!any){done++;continue;}
  fill(used,used+4096,0);used[LP[s0]]=1;nn+=nod;nod=0;NL=max(NT/(long)st.size()*4,1000L);stop_=false;rec(s0,0,0,0,0);if(!stop_)done++;}nod+=nn;
 struct TR{int8_t p[9];int v;};vector<vector<TR>> TP;{ifstream f("tpl11b");string l;while(getline(f,l)){istringstream z(l);string w;vector<TR> r;int dq=0;while(z>>w){TR q;for(int k=0;k<K;k++)q.p[k]=w[k]-'0';q.v=w[K]-'0';dq+=q.v-(w[2*K+1]-'0');r.push_back(q);}if(dq==0&&r.size()<=8)TP.push_back(r);}}
 vector<vector<array<int,2>>> TS(TP.size());for(size_t t=0;t<TP.size();t++){int m=TP[t].size();TS[t].resize(R*m);for(int r=0;r<R;r++)for(int i=0;i<m;i++){P q;for(int k=0;k<K;k++)q[k]=S[reps[r]][TP[t][i].p[k]];int j=idx(q);TS[t][r*m+i]={rep[j],ge[j]};}}
 vector<int> inv(h);for(int i=0;i<h;i++)for(int j=0;j<h;j++)if(mul[i*h+j]==0)inv[i]=j;
 vector<int> at(R,0),of(R);for(auto&d:D){auto&q=d.second;int r=q.st,g=0;vector<int> rs;for(char ch:q.u){int v=ch-'0';at[r]=v;of[r]=inv[g];rs.push_back(r);g=mul[g*h+V[r][v]];r=G[r][v];}vector<int> uu(h);iota(uu.begin(),uu.end(),0);int n=h;auto fd=[&](int i){while(uu[i]!=i)i=uu[i]=uu[uu[i]];return i;};auto un=[&](int a,int b){a=fd(a);b=fd(b);if(a!=b){uu[a]=b;n--;}};
  for(int i=0;i<h;i++)un(i,mul[i*h+g]);for(size_t t=0;t<TP.size();t++){int m=TP[t].size();for(int x:rs){if(at[x]!=TP[t][0].v)continue;auto*s=&TS[t][x*m];bool ok=true;for(int i=1;i<m&&ok;i++)ok=at[s[i][0]]==TP[t][i].v;if(!ok)continue;int o0=mul[s[0][1]*h+of[x]];for(int i=1;i<m;i++){int o1=mul[s[i][1]*h+of[s[i][0]]];if(o0!=o1)for(int g2=0;g2<h;g2++)un(mul[g2*h+o0],mul[g2*h+o1]);}}}
  for(int x:rs)at[x]=0;q.w=n;}
 ofstream o(a[5]);if(0)o<<L<<" "<<h<<"\n";for(auto&d:D){auto&q=d.second;o<<q.c<<" "<<q.w<<" ";for(int k=0;k<K;k++)o<<char('0'+S[reps[q.st]][k]);o<<" "<<q.len<<" "<<q.u;for(short v:d.first)o<<" "<<v;o<<"\n";}
 map<pair<int,int>,int> hh;for(auto&d:D)hh[{d.second.len,d.second.c}]++;printf("starts finished %d of %zu ",done,st.size());printf("%s orbits %d bad states %d nodes %ld cycles %ld columns %zu |",a[1],L,bad,nod,cnt,D.size());for(auto&q:hh)printf(" %d/%d:%d",q.first.second,q.first.first,q.second);puts("");}
