// round trips over cut points, walks may be cut again up to REV times. Every one found is applied to the plan and its pieces are counted.
// usage: dfs2 BASE D RHO REV SECONDS PART PARTS OUT EFF    keeps joins with (dQ+dT) <= -EFF*(walks joined)   or odd effects
#include "core.h"
struct E{int b,c,v,p,u;};int n,na,nr;vector<int> S0,w,rp;vector<vector<E>> g;double rho,sec,eff;int st,REV;vector<pair<int,int>> path;long nodes=0,cyc_=0;chrono::steady_clock::time_point t0;bool stop_=false;map<array<int,4>,long> H;ofstream o;int Tb;vector<char> used;int cw[5040];map<array<int,4>,int> wr;
string sts(int s){string t;for(int k=0;k<8;k++)t+=char('0'+S[s][k]);return t;}
void leaf(int c2,int d,int rev){cyc_++;static int sl[400],oa[400],ov[400];int m=0;static vector<int> tc(L,0);static int tk2=0;tk2++;bool ok=true;auto set_=[&](int s,int v,bool mid){int l=LP[s];if(tc[l]==tk2){ok=false;return;}tc[l]=tk2;sl[m]=l;oa[m]=at[l];ov[m++]=val[l];at[l]=s;val[l]=v;};
 for(auto&q:path){auto&e=g[q.first][q.second];if(ok)set_(S0[q.first],e.v,0);if(ok)set_(e.p,e.u,1);if(!ok)break;}
 if(ok){int t=fastT(m,sl,oa,ov);int s=c2+t-Tb;array<int,4> k{d,rev,c2,t-Tb};H[k]++;
  if(s<=-eff*(d-rev-1)&&wr[k]++<60){o<<c2<<" "<<d;for(auto&q:path){auto&e=g[q.first][q.second];o<<" "<<sts(S0[q.first])<<" "<<e.v<<" "<<sts(e.p)<<" "<<e.u;}o<<"\n";}}
 for(int i=0;i<m;i++){at[sl[i]]=oa[i];val[sl[i]]=ov[i];}}
void rec(int x,int mask,int d,int c,int rev){if(stop_)return;if(!(++nodes&0xffff)&&chrono::duration<double>(chrono::steady_clock::now()-t0).count()>sec){stop_=true;return;}
 for(size_t k=0;k<g[x].size();k++){auto&e=g[x][k];int c2=c+e.c;if(c2>rho*(d+1)+1e-9)break;if(e.b==st){path.push_back({x,(int)k});if(d+1>2&&d+1<100)leaf(c2,d+1,rev);path.pop_back();continue;}
  if(used[e.b]||d>=100)continue;int r2=rev+(cw[w[e.b]]>0);if(r2>REV)continue;used[e.b]=1;cw[w[e.b]]++;path.push_back({x,(int)k});rec(e.b,0,d+1,c2,r2);path.pop_back();used[e.b]=0;cw[w[e.b]]--;if(stop_)return;}}
int main(int c,char**a){{ofstream f("/tmp/empty_tpl");}init(a[1],"/tmp/empty_tpl");int rl;Tb=stateT(&rl);build();ifstream f(a[2]);rho=atof(a[3]);REV=atoi(a[4]);sec=atof(a[5]);int part=atoi(a[6]),parts=atoi(a[7]);o.open(a[8]);eff=atof(a[9]);f>>n>>na>>nr;S0.resize(n);w.resize(n);rp.resize(n);g.resize(n);used.assign(n,0);auto rd=[&](const string&s){P p;for(int k=0;k<8;k++)p[k]=s[k]-'0';return idx(p.data());};
 for(int i=0;i<n;i++){string s;int z;f>>s>>w[i]>>rp[i]>>z;S0[i]=rd(s);}for(int i=0;i<na;i++){int x;E e;string s;f>>x>>e.b>>e.c>>e.v>>s>>e.u;e.p=rd(s);g[x].push_back(e);}for(auto&v:g)sort(v.begin(),v.end(),[](const E&x,const E&y){return x.c<y.c;});
 t0=chrono::steady_clock::now();int k=0,dn=0,tot=0;for(int i=0;i<n;i++)if(rp[i]&&k++%parts==part){tot++;if(stop_)continue;st=i;used[i]=1;cw[w[i]]++;rec(i,0,0,0,0);used[i]=0;cw[w[i]]--;if(!stop_)dn++;}
 printf("part %d starts %d of %d nodes %ld round trips %ld %.0fs\n",part,dn,tot,nodes,cyc_,chrono::duration<double>(chrono::steady_clock::now()-t0).count());
 vector<pair<double,array<int,4>>> v;for(auto&h:H){int j=max(1,h.first[0]-h.first[1]-1);v.push_back({(h.first[2]+h.first[3])/(double)j,h.first});}sort(v.begin(),v.end());for(size_t i=0;i<v.size()&&i<14;i++){auto&k=v[i].second;printf("  %.2f per join: cuts %d again %d dQ %d dT %d x%ld\n",v[i].first,k[0],k[1],k[2],k[3],H[k]);}}
