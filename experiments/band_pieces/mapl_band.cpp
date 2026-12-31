// Band version (issue 334, 31 Dec): candidates need value >= TG (a multiple of 5) and MINN <= 1-cycles on the main path <= MAXN.
// MAP-Elites over main paths of seven symbols, archive by length and build. Tables, reversal and the forced-choice
// test follow experiments/map_elites/escape.cpp (Codex, #286). Every run starts from one single row of 6.
#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <map>
#include <random>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>
using namespace std;
constexpr int N=5040,C=720,Q=840;
int cls[N],edge_[N],nxt[N],jmp[N][30],rv[N],backJ[30],ew[N][6],arcs[Q][6],inc[C][7],sym[Q];
string perm[N];vector<string> ords;map<string,int> idx;
int T=15,MINR=56,MAXR=90,NJ=30,MINN=0,MAXN=720;double WG=1.0,WS=.05,WL=0;int BUILD=1;
inline int D(unsigned char x){return 1+x/30;} inline int J(unsigned char x){return x%30;}
inline char row(int d,int j=5){return char((d-1)*30+j);} inline int val(unsigned char x){return D(x)-(J(x)<6?5:10);}
string show(const string&z){string s;for(auto x:z){s+=char('0'+D(x));if(J(x)!=5)s+="["+ords[J(x)]+"]";}return s;}
string parse(const string&s){string z;for(size_t i=0;i<s.size();){int d=s[i++]-'0',j=5;if(i<s.size()&&s[i]=='['){size_t e=s.find(']',i);j=int(find(ords.begin(),ords.end(),s.substr(i+1,e-i-1))-ords.begin());i=e+1;}assert(j<30);z+=row(d,j);}return z;}
inline int after(int e,char a){return jmp[ew[e][D(a)-1]][J(a)];}
void init(){
  ifstream f("perm.dat"),g("graph.txt");int cnt[C]={};
  for(int i=0;i<N;i++){f>>perm[i]>>cls[i]>>edge_[i];assert(f);idx.emplace(perm[i],i);sym[edge_[i]]=perm[i][0]-'1';}
  for(int q=0;q<Q;q++)for(int&c:arcs[q]){g>>c;assert(g);inc[c][cnt[c]++]=q;}
  for(string j:{"123","1234"})do ords.push_back(j);while(next_permutation(j.begin(),j.end()));
  for(int j=0;j<30;j++){auto a=ords[j],b=a;int l=a.size();for(int i=0;i<l;i++)b[l-(a[i]-'0')]=char('0'+l-i);backJ[j]=int(find(ords.begin(),ords.end(),b)-ords.begin());assert(backJ[j]<30);}
  for(int e=0;e<N;e++){string x=perm[e].substr(6)+perm[e].substr(0,6);rv[e]=idx.at(string(x.rbegin(),x.rend()));nxt[e]=idx.at(x.substr(2)+x[1]+x[0]);
    for(int j=0;j<30;j++){string y=x.substr(ords[j].size());for(char a:ords[j])y+=x[a-'1'];jmp[e][j]=idx.at(y);}}
  vector<int> sv(edge_,edge_+N);
  for(int e=0;e<N;e++){edge_[e]=sv[idx.at(perm[e].substr(6)+perm[e].substr(0,6))];for(int i=0,t=e;i<6;i++,t=nxt[t])ew[e][i]=t;}
  for(int e=0;e<N;e++)for(int j=0;j<30;j++)assert(jmp[rv[jmp[e][j]]][backJ[j]]==rv[e]);
}
string flip(const string&z){string b;for(int i=0;i<(int)z.size();i++)b+=row(D(z[i]),i?backJ[J(z[i-1])]:5);reverse(b.begin(),b.end());return b;}
struct Board{bool m[C]{},ban[Q]{};int n=0,s=0;
  bool add(int e,char x){for(int i=0;i<D(x);i++){int c=cls[ew[e][i]];if(m[c])return false;m[c]=true;}ban[edge_[e]]=true;n+=D(x);s+=val(x);return true;}
  bool replay(const string&z){int e=0;for(char x:z){if(!add(e,x))return false;e=after(e,x);}return true;}};
// contract forced loops; true when no isolated component appears
int badCount(const Board&b){
  int a[C+1];for(int i=0;i<C;i++)a[i]=b.m[i]?C:i;a[C]=C;
  auto get=[&](int c){while(a[c]!=c)c=a[c]=a[a[c]];return c;};
  auto legal=[&](int q){if(b.ban[q])return false;int r[6];for(int j=0;j<6;j++){r[j]=get(arcs[q][j]);for(int i=0;i<j;i++)if(r[i]==r[j])return false;}return true;};
  for(;;){int deg[C+1]={},last[C+1]={},forced=-1,left=0;
    for(int q=0;q<Q;q++)if(legal(q))for(int c:arcs[q]){int x=get(c);deg[x]++;last[x]=q;}
    for(int i=0;i<=C;i++)if(get(i)==i)left++;
    if(left==1)return 0;int bad=0;
    for(int i=0;i<=C;i++)if(get(i)==i){bad+=!deg[i];if(deg[i]==1)forced=last[i];}
    if(forced<0)return bad;
    int x=C;for(int c:arcs[forced])x=min(x,get(c));for(int c:arcs[forced])if(get(c)==C)x=C;for(int c:arcs[forced])a[get(c)]=x;}
}
// steps of the exact search (always the class with fewest options, as superperm.forest.settle) up to a cap; 0 nodes on a dead end at once
struct Solver{int oa[Q*6],oq[Q*6],add[Q*6][5],no,kill[Q*6],av[C],par[C];const Board*b;long long nodes,cap;vector<int> cov[C],sol;
  int dfs(int left){if(!left)return 1;int g=-1,m=1<<30;for(int i=0;i<C;i++)if(!b->m[i]&&par[i]<0&&av[i]<m){m=av[i];g=i;if(!m)return 0;}
    for(int h:cov[g]){if(kill[h])continue;int x=oa[h];while(par[x]>=0)x=par[x];bool cyc=false;for(int a:add[h])cyc|=a==x;if(cyc)continue;
      if(nodes>=cap)return -1;++nodes;for(int a:add[h]){par[a]=oa[h];for(int t:cov[a])if(!kill[t]++)for(int c:add[t])--av[c];}
      sol.push_back(oq[h]);int res=dfs(left-5);if(res)return res;sol.pop_back();
      for(int a:add[h]){par[a]=-1;for(int t:cov[a])if(!--kill[t])for(int c:add[t])++av[c];}}
    return 0;}
  int solve(const Board&B,long long c){b=&B;cap=c;nodes=0;no=0;sol.clear();for(int i=0;i<C;i++){cov[i].clear();par[i]=-1;}
    if((C-B.n)%5)return 0;
    for(int q=0;q<Q;q++)if(!B.ban[q]){int n=0;for(int x:arcs[q])n+=B.m[x];if(n>1)continue;for(int x:arcs[q])if(!n||B.m[x]){oa[no]=x;oq[no]=q;kill[no]=0;int k=0;for(int a:arcs[q])if(a!=x){add[no][k++]=a;cov[a].push_back(no);}no++;}}
    for(int i=0;i<C;i++)av[i]=cov[i].size();return dfs(C-B.n);}};
Solver sv;
struct Frag{string z;int gain;};vector<Frag> bank[N];
void enumerate(int e,int budget,int sc,string&z,bool*seen){if(z.size()>=4)return;
  for(int d=6;d>=max(1,6-budget);d--){bool ok=true;for(int k=0;k<d;k++)ok&=!seen[cls[ew[e][k]]];if(!ok)continue;
    for(int k=0;k<d;k++)seen[cls[ew[e][k]]]=true;
    for(int j=0;j<6;j++){int y=jmp[ew[e][d-1]][j];if(seen[cls[y]])continue;z+=row(d,j);bank[y].push_back({z,sc+d-5});enumerate(y,budget-6+d,sc+d-5,z,seen);z.pop_back();}
    for(int k=0;k<d;k++)seen[cls[ew[e][k]]]=false;}}
int relative(int e,int y){char tr[8];for(int i=0;i<7;i++)tr[perm[e][i]-'0']=char('1'+i);string r=perm[y];for(char&x:r)x=tr[x-'0'];return idx.at(r);}
struct Elite{string z;double q;int s;int use=0;};
mt19937_64 rng;int pick(int n){return int(rng()%n);}
vector<Elite> el;unordered_map<int,int> pos;unordered_set<uint64_t> seen_;long long att=0,valid=0,full=0,gapfree=0,surv=0,hard=0,best_=0;int minmu=99;long long CAP=3000;int BM=0;double DEC=0;double WO=0,WB=.1,WN=.5,WM=0;int K1=0;long long QUIT=-1;double SECS=1e9;
bool tail(string&z){bool rev=pick(2);if(rev)z=flip(z);int n=z.size(),drop=min(n-1,pick(10)<7?pick(8):pick(n));n-=drop;z.resize(n);
  Board b;int e=0;for(int i=0;i<n-1;i++){b.add(e,z[i]);e=after(e,z[i]);}
  int rem=1+pick(pick(3)?12:24);bool first=true;int bias=pick(5);
  while(rem--){int a=0;while(a<6&&!b.m[cls[ew[e][a]]])a++;if(!a)return false;int d=a;
    if(first&&pick(4))d=min(a,D(z.back()));else while(d>1&&!pick(8))d--;
    d=min(d,25-b.s);if(d<=0)return false;if(first){z.pop_back();first=false;}
    b.add(e,row(d));z+=row(d);if(!rem||b.s==20)break;
    int w=ew[e][d-1],wh=-1;double best=-1e6;
    for(int j=0;j<NJ;j++){if(K1&&j>=6&&j<29)continue;int y=jmp[w][j],k=0;while(k<6&&!b.m[cls[ew[y][k]]])k++;if(!k)continue;double m=k-(j>=6?5.:0.)+(bias==0?5.:1.75)*pick(10000)*1e-4;if(m>best){best=m;wh=j;}}
    if(wh<0)break;z.back()=row(d,wh);if(wh>=6)b.s-=5;e=jmp[w][wh];}
  if(rev)z=flip(z);return true;}
bool inside(string&z){int n=z.size();if(n<3)return false;int i=pick(n-1),k=i+1+pick(min(n-i-1,6)),e=0;for(int t=0;t<i;t++)e=after(e,z[t]);int y=e,base=0;for(int t=i;t<k;t++){y=after(y,z[t]);base+=val(z[t]);}
  auto&a=bank[relative(e,y)];if(a.empty())return false;int ch=-1,bg=-20,al=pick(5);
  for(int t=0;t<min(60,int(a.size())+5);t++){int j=pick(a.size());if(a[j].gain<base-al||a[j].gain<=bg||!z.compare(i,k-i,a[j].z))continue;ch=j;bg=a[j].gain;}
  if(ch<0)return false;z.replace(i,k-i,a[ch].z);return true;}
bool pivot(string&z){int n=z.size();if(n<2)return false;int i=pick(n-1),j=pick(6)?pick(6):K1?29:pick(NJ),d=pick(3)?D(z[i]):3+pick(4);if(z[i]==row(d,j))return false;z[i]=row(d,j);return true;}
// put a stretch of another elite (or of the same path, or its mirror image) at one place of the path
bool splice(string&z){string o=pick(3)?el[pick(el.size())].z:z;if(pick(2))o=flip(o);int n=z.size(),m=o.size();if(n<2||m<2)return false;
  int l=1+pick(min(m-1,pick(2)?12:40)),s=pick(m-l+1);string seg=o.substr(s,l);
  int i=pick(3)?pick(2)*n:pick(n),cut=i<n?pick(min(n-i,20)+1):0;
  if(J(seg.back())==5&&s+l==m)seg.back()=row(D(seg.back()),pick(6));
  if(i==0)cut=pick(min(n-1,20)+1);if(i==n){int c=pick(min(n-1,20)+1);z.resize(n-c);z.back()=row(D(z.back()),pick(8)?pick(6):K1?29:pick(NJ));z+=seg;z.back()=row(D(z.back()));return true;}
  z.replace(i,cut,seg);z.back()=row(D(z.back()));return true;}
// blocks = stretches between four-letter joins; replace, insert, drop or swap whole blocks (own, another elite's, mirrored)
vector<string> blocks(const string&z){vector<string> b(1);for(char x:z){b.back()+=x;if(J(x)>=6)b.emplace_back();}if(b.back().empty())b.pop_back();return b;}
bool blockmove(string&z){auto a=blocks(z);string o=pick(3)?el[pick(el.size())].z:z;if(pick(2))o=flip(o);auto b=blocks(o);string g=b[pick(b.size())];int i=pick(a.size()),m=pick(10);
  int j4=29;for(char x:z)if(J(x)>=6&&pick(2))j4=J(x);
  if(m<5)a[i]=g;else if(m<7)a.insert(a.begin()+i,g);else if(m<8){if(a.size()<2)return false;a.erase(a.begin()+i);}else swap(a[i],a[pick(a.size())]);
  z.clear();for(size_t t=0;t<a.size();t++){if(J(a[t].back())<6)a[t].back()=row(D(a[t].back()),j4);z+=a[t];}
  z.back()=row(D(z.back()));return true;}
uint64_t h64(const string&z){uint64_t h=1469598103934665603ull;for(unsigned char c:z){h^=c;h*=1099511628211ull;h^=h>>29;}return h;}
void consider(const string&z){
  int R=z.size();if(K1)for(char x:z)if(J(x)>=6&&J(x)!=29)return;Board b;if(!b.replay(z)||b.s<-6||b.s>20)return;++valid;
  string f=flip(z);if(!seen_.insert(h64(min(f,z))).second)return;if(seen_.size()>6000000)seen_.clear();
  int deg[C]={},us[7]={};
  for(int q=0;q<Q;q++)if(!b.ban[q]){int n=0;for(int c:arcs[q])if(b.m[c]&&++n==2)break;if(n<2){us[sym[q]]++;for(int c:arcs[q])deg[c]++;}}
  int gaps=0,one=0;for(int c=0;c<C;c++)if(!b.m[c]){gaps+=!deg[c];one+=deg[c]==1;}
  int mu=1000,mz=0;for(int i=0;i<7;i++)if(us[i]<mu){mu=us[i];mz=i;}
  int fr=0;if(BUILD==2){int e=0;for(int i=0;i<R;i++){fr+=(D(z[i])>1)*(sym[edge_[e]]==mz);if(i+1<R)e=after(e,z[i]);}}
  double q=-WM*mu+min(b.s,T)-WG*gaps-WS*one+WL*min(b.n,MINN)/100.;bool ok=false;
  if(b.s>=T&&b.s%5==0&&R>=MINR&&b.n>=MINN&&b.n<=MAXN){++full;if(!gaps){++gapfree;q+=1;int bad=badCount(b);q-=WB*min(bad,10);if(!bad){ok=true;++surv;int w=sv.solve(b,CAP);q+=2+WN*log2(1.+sv.nodes);best_=max(best_,sv.nodes);if(w)++hard;cout<<(w==1?"W ":"H ")<<b.s<<" "<<R<<" "<<show(z)<<" "<<w<<" "<<sv.nodes<<" "<<mu<<" "<<att<<" "<<b.n<<"\n";if(w==1)cout.flush();}}}
  int k4=0;for(char x:z)k4+=J(x)>=6;minmu=min(minmu,!gaps&&b.s>=T&&R>=MINR?mu:99);
  int bb=!BUILD?0:mu==0?0:mu<=4?1:mu<=8?2:mu<=14?3:mu<=20?4:mu<=28?5:mu<=40?6:7;int od=0;for(char x:z)od+=J(x)<5;if(BUILD==3){bb=(mu<=4?0:mu<=8?1:mu<=16?2:mu<=28?3:4)*4+(od<=1?0:od<=3?1:od<=6?2:3);q-=WO*od;}else bb=bb*3+(fr==0?0:fr<=6?1:2);
  int sb=b.s>=T?2:b.s>=T-4?1:0;
  int cell=(((min(R/3,63)*10+min(k4,9))*24+bb)*3+sb)*4+min(gaps/2,3);
  auto it=pos.find(cell);if(it==pos.end()){pos.emplace(cell,el.size());el.push_back({z,q,b.s});}
  else{auto&v=el[it->second];if(q>v.q||(q==v.q&&!pick(3)))v={z,q,b.s};}}
int main(int c,char**v){
  auto E=[](const char*n,double d){auto p=getenv(n);return p?atof(p):d;};
  T=E("TG",15);MINN=E("MINN",0);MAXN=E("MAXN",720);WL=E("WL",0);MINR=E("MINR",56);MAXR=E("MAXR",90);NJ=E("NJ",30);WG=E("WG",1);WS=E("WS",.05);BUILD=E("BUILD",1);int TOUR=E("TOUR",4);CAP=E("CAP",3000);WN=E("WN",.5);WB=E("WB",.1);WO=E("WO",0);BM=E("BM",12);DEC=E("DEC",.01);WM=E("WM",0);K1=E("K1",0);QUIT=E("QUIT",-1);SECS=E("SECS",1e9);auto T0=chrono::steady_clock::now();
  init();string z;bool sn[C]={};enumerate(0,5,0,z,sn);
  long long n=atoll(v[1]);
  for(int a=2;a<c;a++){if(chrono::duration<double>(chrono::steady_clock::now()-T0).count()>SECS)break;rng.seed(atoll(v[a]));el.clear();pos.clear();seen_.clear();att=valid=full=gapfree=surv=hard=best_=0;minmu=99;auto t0=chrono::steady_clock::now();
    consider(string(1,row(6)));
    if(auto p=getenv("POOL")){ifstream f(p);string t;vector<string> P;while(f>>t)P.push_back(parse(t));shuffle(P.begin(),P.end(),rng);int k=E("TAKE",1e9);for(int i=0;i<(int)P.size()&&i<k;i++)consider(P[i]);}
    while(att<n){if(att==QUIT&&!hard)break;++att;int e=pick(el.size());for(int t=1;t<(pick(4)?TOUR:1);t++){int o=pick(el.size());if(el[o].q-DEC*el[o].use>el[e].q-DEC*el[e].use)e=o;}el[e].use++;
      string p=el[e].z;int r=pick(100);bool ok=r<40?tail(p):r<65?inside(p):r<75?pivot(p):r<75+BM?blockmove(p):splice(p);
      if(ok&&p.size()<=(size_t)MAXR){p.back()=row(D(p.back()));consider(p);}}
    if(getenv("DUMP"))for(auto&e:el)if(e.s>=T-2&&e.z.size()>=50u)cout<<"E "<<e.s<<" "<<e.z.size()<<" "<<show(e.z)<<" "<<e.q<<"\n";cout<<"S att "<<att<<" seed "<<v[a]<<" valid "<<valid<<" cells "<<el.size()<<" long "<<full<<" gapfree "<<gapfree<<" surv "<<surv<<" hard "<<hard<<" maxnodes "<<best_<<" minmu "<<minmu<<" sec "<<chrono::duration<double>(chrono::steady_clock::now()-t0).count()<<endl;}
}
