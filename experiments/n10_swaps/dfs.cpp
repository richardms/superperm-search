// all round trips over cut points with average cost <= RHO, every base walk cut at most once.
// started behind a place from which every prefix has average <= RHO.  usage: dfs D RHO SECONDS PART PARTS OUT MAXPERSIZE [seed]
#include <bits/stdc++.h>
using namespace std;typedef unsigned long long u64;struct E{int b,c,v;string p;int u;};
int n,na,nr;vector<string> S;vector<int> w,rp,ln;vector<vector<E>> g;double rho,sec;int st;vector<pair<int,int>> path;long nodes=0;chrono::steady_clock::time_point t0;bool stop_=false;map<int,map<int,long>> H;ofstream o;int mxs;map<pair<int,int>,int> wr;
void rec(int x,u64 mask,int d,int c){if(stop_)return;if(!(++nodes&0xfffff)&&chrono::duration<double>(chrono::steady_clock::now()-t0).count()>sec){stop_=true;return;}
 for(size_t k=0;k<g[x].size();k++){auto&e=g[x][k];int c2=c+e.c;if(c2>rho*(d+1)+1e-9)break;
  if(e.b==st){H[d+1][c2]++;if(wr[{d+1,c2}]++<mxs){path.push_back({x,(int)k});o<<c2<<" "<<d+1;for(auto&q:path){auto&z=g[q.first][q.second];o<<" "<<S[q.first]<<" "<<z.v<<" "<<z.p<<" "<<z.u;}o<<"\n";path.pop_back();}continue;}
  if(mask>>w[e.b]&1)continue;path.push_back({x,(int)k});rec(e.b,mask|1ull<<w[e.b],d+1,c2);path.pop_back();if(stop_)return;}}
int main(int c,char**a){ifstream f(a[1]);rho=atof(a[2]);sec=atof(a[3]);int part=atoi(a[4]),parts=atoi(a[5]);o.open(a[6]);mxs=atoi(a[7]);f>>n>>na>>nr;S.resize(n);w.resize(n);rp.resize(n);ln.resize(n);g.resize(n);for(int i=0;i<n;i++)f>>S[i]>>w[i]>>rp[i]>>ln[i];for(int i=0;i<na;i++){int x;E e;f>>x>>e.b>>e.c>>e.v>>e.p>>e.u;g[x].push_back(e);}for(auto&v:g)sort(v.begin(),v.end(),[](const E&x,const E&y){return x.c<y.c;});
 t0=chrono::steady_clock::now();int k=0,dn=0;vector<int> r;for(int i=0;i<n;i++)if(rp[i])r.push_back(i);
 for(int i:r)if(k++%parts==part){st=i;rec(i,1ull<<w[i],0,0);if(stop_)break;dn++;}
 printf("part %d starts done %d of %zu nodes %ld\n",part,dn,r.size()/parts,nodes);for(auto&h:H){printf(" size %d:",h.first);int q=0;for(auto&z:h.second)if(q++<4)printf(" %d(%.2f)x%ld",z.first,(double)z.first/h.first,z.second);puts("");}}
