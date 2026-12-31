// choose a set of independent joins on the base plan: cost Q + A*T. usage: units BASE LIB A T0 T1 SECONDS SEED OUT CYCLES GOAL
#include "core.h"
struct U{int dq,n,dr;vector<int> l,oa,ov,na,nv;};
int main(int c,char**a){{ofstream f("/tmp/empty_tpl");}init(a[1],"/tmp/empty_tpl");double A=atof(a[3]),T0=atof(a[4]),T1=atof(a[5]),sec=atof(a[6]);s0=atoi(a[7])*0x9E3779B97F4A7C15ull+1;s1=~s0;for(int i=0;i<30;i++)rn();string out=a[8];int cyc=atoi(a[9]),goal=atoi(a[10]);double B=c>11?atof(a[11]):0;
 vector<U> u;{ifstream f(a[2]);string s;while(getline(f,s)){istringstream z(s);U x;x.dr=0;z>>x.dq>>x.n;string w;while(z>>w){P p,q;for(int k=0;k<8;k++)p[k]=w[k]-'0',q[k]=w[9+k]-'0';int i=idx(p.data()),j=idx(q.data());x.l.push_back(LP[i]);x.oa.push_back(i);x.ov.push_back(w[8]-'0');x.na.push_back(w[17]==48?-1:j);x.nv.push_back(w[17]-48);x.dr+=(w[17]==48)-(w[8]==48);if(w[8]==48)x.oa.back()=-1;}
   bool ok=true;for(int i=0;i<x.n;i++)if(at[x.l[i]]!=x.oa[i]||(x.oa[i]>=0&&val[x.l[i]]!=x.ov[i]))ok=false;if(ok)u.push_back(x);}}
 int m=u.size();vector<vector<int>> by(L);for(int i=0;i<m;i++)for(int l:u[i].l)by[l].push_back(i);vector<int> on,pos(m,-1),own(L,-1);
 int Q=0,rl;for(int l=0;l<L;l++)if(at[l]>=0)Q+=8-val[l];int T=stateT(&rl);build();printf("base %d+%d joins %d\n",Q,T,m);auto t0=chrono::steady_clock::now();
 double R0=rl;double bs=1e9;int best=1e9,bq=0,bt=0,cb=1e9,ci=0,br=0;long ev=0,ac=0;double Tm=T0;map<int,long> H;set<size_t> hs;int saved=0;
 for(long it=0;;it++){if(!(it&255)){double fr=chrono::duration<double>(chrono::steady_clock::now()-t0).count()/sec;if(fr>=1)break;double z=fr*cyc;int k=z;z-=k;Tm=T0*pow(T1/T0,z);if(k!=ci){printf("%d ",cb);fflush(stdout);cb=1e9;ci=k;}}
  // pick a join; put it in and take out whatever it meets, or take it out
  vector<int> rem;int add=-1;int i=ri(m);if(pos[i]>=0||(on.size()&&ur()<.1)){if(pos[i]<0)i=on[ri(on.size())];rem.push_back(i);}else{add=i;for(int l:u[i].l)if(own[l]>=0&&find(rem.begin(),rem.end(),own[l])==rem.end())rem.push_back(own[l]);if(rem.size()>3)continue;if(on.size()&&ur()<.4){int r=on[ri(on.size())];if(find(rem.begin(),rem.end(),r)==rem.end())rem.push_back(r);}}
  int dq=add>=0?u[add].dq:0;for(int r:rem)dq-=u[r].dq;double dr=add>=0?u[add].dr:0;for(int r:rem)dr-=u[r].dr;double lim=-Tm*log(ur()+1e-300);if(dq+B*dr+A*(1-T)>lim)continue;
  static vector<int> sl,oa,ov;sl.clear();oa.clear();ov.clear();static vector<int> tc(L,0);static int tk2=0;tk2++;auto touch=[&](int l){if(tc[l]!=tk2){tc[l]=tk2;sl.push_back(l);oa.push_back(at[l]);ov.push_back(val[l]);}};
  for(int r:rem)for(int k=0;k<u[r].n;k++){int l=u[r].l[k];touch(l);at[l]=u[r].oa[k];val[l]=u[r].ov[k];}if(add>=0)for(int k=0;k<u[add].n;k++){int l=u[add].l[k];touch(l);at[l]=u[add].na[k];val[l]=u[add].nv[k];}
  if(sl.size()>240){for(size_t k=0;k<sl.size();k++){at[sl[k]]=oa[k];val[sl[k]]=ov[k];}continue;}
  int t=fastT(sl.size(),sl.data(),oa.data(),ov.data());if(!(ev++&0x3fff)){int z,y=stateT(&z);if(y!=t){printf("MISMATCH %d %d\n",y,t);return 1;}}
  if(dq+B*dr+A*(t-T)<=lim){R0+=dr;ac++;build();for(int r:rem){int p=pos[r];on[p]=on.back();pos[on[p]]=p;on.pop_back();pos[r]=-1;for(int l:u[r].l)own[l]=-1;}if(add>=0){pos[add]=on.size();on.push_back(add);for(int l:u[add].l)own[l]=add;}
   Q+=dq;T=t;int s=Q+T;cb=min(cb,s);if(s<2845)H[s]++;if(s+B*R0<bs-1e-9){bs=s+B*R0;best=s;bq=Q;bt=T;br=R0;save(out);}
   if(s<=goal){size_t h=0;for(int l=0;l<L;l++)h=h*1000003+at[l]*9+val[l];if(hs.insert(h).second&&saved<200){save(out+"_"+to_string(Q)+"_"+to_string(T)+"_"+to_string(saved++));}}}
  else for(size_t k=0;k<sl.size();k++){at[sl[k]]=oa[k];val[sl[k]]=ov[k];}}
 printf("%d | best %d (Q %d T %d of them rowless %d) evals %ld accepted %ld :",cb,best,bq,bt,br,ev,ac);int k=0;for(auto&h:H)if(k++<6)printf(" %d x%ld",h.first,h.second);puts("");}
