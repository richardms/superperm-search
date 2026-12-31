// every combination of up to three swaps on a plan. usage: deep PLAN TEMPLATES TARGET(Q+T+rowless kept if <=) OUTPREFIX PART PARTS SECONDS DEPTH
#include "core.h"
struct Mv{int dq,dr,n;int sl[13],oa[13],ov[13],na[13],nv[13];};
bool fits(const Mv&m){for(int i=0;i<m.n;i++)if(at[m.sl[i]]!=m.oa[i]||(m.oa[i]>=0&&val[m.sl[i]]!=m.ov[i]))return false;return true;}
void app(const Mv&m){for(int i=0;i<m.n;i++){at[m.sl[i]]=m.na[i];val[m.sl[i]]=m.nv[i];}}
void und(const Mv&m){for(int i=0;i<m.n;i++){at[m.sl[i]]=m.oa[i];val[m.sl[i]]=m.ov[i];}}
void moves(vector<Mv>&o,int mx){o.clear();set<vector<int>> seen;for(int l=0;l<L;l++){int x=at[l];if(x<0)continue;for(auto&t:tp[val[l]]){if(t.dq>mx||t.r.size()>13)continue;const P&X=S[x];Mv m;m.n=t.r.size();m.dq=t.dq;m.dr=t.dr;bool ok=true;
  for(int i=0;i<m.n;i++){auto&r=t.r[i];int8_t y[8];for(int k=0;k<8;k++)y[k]=X[r.a[k]];int s=i?idx(y):x,g=LP[s];if(r.v==0?at[g]>=0:(at[g]!=s||val[g]!=r.v)){ok=false;break;}
   m.sl[i]=g;m.oa[i]=r.v?s:-1;m.ov[i]=r.v;if(r.u){for(int k=0;k<8;k++)y[k]=X[r.b[k]];m.na[i]=idx(y);}else m.na[i]=-1;m.nv[i]=r.u;}
  if(!ok)continue;vector<int> z;for(int i=0;i<m.n;i++)z.push_back(m.sl[i]*9*1+0),z.push_back(m.na[i]*9+m.nv[i]);{vector<pair<int,int>> q;for(int i=0;i<m.n;i++)q.push_back({m.sl[i],m.na[i]*9+m.nv[i]});sort(q.begin(),q.end());z.clear();for(auto&e:q){z.push_back(e.first);z.push_back(e.second);}}
  if(seen.insert(z).second)o.push_back(m);}}
 sort(o.begin(),o.end(),[](const Mv&a,const Mv&b){return a.dq<b.dq;});}
int main(int c,char**a){init(a[1],a[2]);int goal=atoi(a[3]),part=atoi(a[5]),parts=atoi(a[6]);double sec=atof(a[7]);int depth=atoi(a[8]);auto t0=chrono::steady_clock::now();auto el=[&]{return chrono::duration<double>(chrono::steady_clock::now()-t0).count();};
 int Q=0,rl;for(int l=0;l<L;l++)if(at[l]>=0)Q+=8-val[l];int T=stateT(&rl);build();vector<Mv> A,B;moves(A,16);long ev=0;map<array<int,3>,int> H;int best=9999,ns=0;set<size_t> hs;
 auto test=[&](int q,int r,int t){int s=q+t+r;H[{q,t,r}]++;best=min(best,s);if(s<=goal){size_t h=0;for(int l=0;l<L;l++)h=h*1000003+at[l]*9+val[l];if(hs.insert(h).second&&ns<400){save(string(a[4])+"_"+to_string(q)+"_"+to_string(t)+"_"+to_string(part)+"_"+to_string(ns++));}}};
 int sl[13];long done=0;
 for(size_t i=part;i<A.size();i+=parts){if(el()>sec)break;done++;Mv&m=A[i];build();
  if(m.dq+Q+1+rl+m.dr<=goal){app(m);int t=fastT(m.n,m.sl,m.oa,m.ov);ev++;test(Q+m.dq,rl+m.dr,t);und(m);}
  if(depth<2)continue;app(m);build();int q1=Q+m.dq,r1=rl+m.dr;moves(B,min(16,goal-1-q1));
  for(size_t j=0;j<B.size();j++){Mv&u=B[j];int q2=q1+u.dq,r2=r1+u.dr;if(q2+1+r2>goal)continue;app(u);int t=fastT(u.n,u.sl,u.oa,u.ov);ev++;test(q2,r2,t);
   if(depth>2&&m.dq<=0&&q2+t>Q+T-12){ // third swap, disjoint list
     static Mv d;for(size_t k=j+1;k<B.size();k++){Mv&w=B[k];if(q2+w.dq+1+r2+w.dr>goal)break;if(!fits(w))continue;bool ov=false;for(int e=0;e<w.n&&!ov;e++)for(int f=0;f<u.n;f++)if(w.sl[e]==u.sl[f]){ov=true;break;}if(ov)continue;app(w);
      int s2[26],o2[26],v2[26],n=0;for(int e=0;e<u.n;e++){s2[n]=u.sl[e];o2[n]=u.oa[e];v2[n++]=u.ov[e];}for(int e=0;e<w.n;e++){s2[n]=w.sl[e];o2[n]=w.oa[e];v2[n++]=w.ov[e];}
      int t3=fastT(n,s2,o2,v2);ev++;test(q2+w.dq,r2+w.dr,t3);und(w);if(!(ev&1023)&&el()>sec)break;}}
   und(u);if(el()>sec)break;}
  und(m);}
 printf("part %d: swaps %zu done %ld evals %ld best %d (from %d+%d) %.0fs :",part,A.size(),done,ev,best,Q,T,el());int k=0;map<int,int> f;for(auto&z:H){int s=z.first[0]+z.first[1]+z.first[2];if(s<=best+3)f[s]+=z.second;}for(auto&z:f)printf(" %d x%d",z.first,z.second);puts("");k=0;for(auto&z:H)if(z.first[0]+z.first[1]+z.first[2]<=best+1&&k++<12)printf(" (Q%d T%d R%d)x%d",z.first[0],z.first[1],z.first[2],z.second);puts("");}
