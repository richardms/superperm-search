#include "core.h"
int main(int c,char**a){double A=atof(a[3]),B=atof(a[4]),T0=atof(a[5]),T1=atof(a[6]),sec=atof(a[7]);s0=atoi(a[8])*0x9E3779B97F4A7C15ull+1;s1=~s0;for(int i=0;i<30;i++)rn();string out=a[9];int cyc=c>10?atoi(a[10]):1;
 init(a[1],a[2]);int sl0;
 int Q=0,rl;for(int l=0;l<L;l++)if(at[l]>=0)Q+=8-val[l];int T=stateT(&rl);build();printf("switch loops %d ",nS);printf("start Q %d T %d rowless %d\n",Q,T,rl);
 double best=Q+T;int bq=Q,bt=T,br=rl;auto t0=chrono::steady_clock::now();long it=0,fit=0,ev=0,ac=0;double Tm=T0,fr=0;map<pair<int,int>,int> vis;
 int lc=0,cb=99999;int sl[16],na[16],nv[16];
 for(;;it++){if(!(it&0xffff)){fr=chrono::duration<double>(chrono::steady_clock::now()-t0).count()/sec;if(fr>=1)break;double z=fr*cyc;int ci=z;z-=ci;Tm=T0*pow(T1/T0,z);if(c>11){double A0=atof(a[11]);A=min(1.0,A0*pow(1/A0,z*1.1));if(ci!=lc){printf("cycle best %d ",cb);fflush(stdout);cb=99999;lc=ci;}}}
  int l=ri(L);int x=at[l],v=val[l];if(x<0)continue;if(tp[v].empty())continue;const T_&t=tp[v][ri(tp[v].size())];double lim=-Tm*log(ur()+1e-300);
  if(t.dq+B*t.dr+A*(1-T)>lim)continue;const P&X=S[x];int n=t.r.size();bool ok=true;
  for(int i=0;i<n;i++){const R&r=t.r[i];int8_t y[8];int s;if(i||1){for(int k=0;k<8;k++)y[k]=X[r.a[k]];s=idx(y);}int g=LP[s];
   if(r.v==0){if(at[g]>=0){ok=false;break;}}else if(at[g]!=s||val[g]!=r.v){ok=false;break;}
   sl[i]=g;if(r.u){for(int k=0;k<8;k++)y[k]=X[r.b[k]];na[i]=idx(y);}else na[i]=-1;nv[i]=r.u;}
  if(!ok)continue;fit++;int oa[16],ov[16];for(int i=0;i<n;i++){oa[i]=at[sl[i]];ov[i]=val[sl[i]];}for(int i=0;i<n;i++){at[sl[i]]=na[i];val[sl[i]]=nv[i];}
  int r2=rl+t.dr,T2=fastT(n,sl,oa,ov);if(!(ev++&0xfff)){int z,y=stateT(&z);if(y!=T2||z!=r2){printf("MISMATCH %d %d\n",y,T2);return 1;}}if(t.dq+A*(T2-T)+B*(r2-rl)<=lim){ac++;build();Q+=t.dq;T=T2;rl=r2;double q=Q+T;cb=min(cb,Q+T);vis[{Q,T}]++;if(q<best-1e-9){best=q;bq=Q;bt=T;br=rl;save(out);}}
  else for(int i=0;i<n;i++){at[sl[i]]=oa[i];val[sl[i]]=ov[i];}}
 printf("best Q %d T %d rowless %d sum %d | tries %.2e evals %ld fits %ld accepted %ld | end Q %d T %d\n",bq,bt,br,bq+bt,(double)it,ev,fit,ac,Q,T);
 // least T seen for each Q
 map<int,int> f;for(auto&z:vis){int q=z.first.first,t=z.first.second;if(!f.count(q)||f[q]>t)f[q]=t;}int k=0;for(auto&z:f)if(z.first+z.second<=best+14&&k++<14)printf("%d+%d ",z.first,z.second);puts("");save(out+".end");}
