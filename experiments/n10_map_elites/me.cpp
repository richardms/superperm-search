// MAP-Elites over n = 10 plans. A cell = (number of pieces T, number of untouched 7-row walks); it keeps the plan with least Q.
// Moves: small swaps (templates), round trips found on the plan as it is, and pieces of difference taken over from another cell's plan (under a random relabelling).
// usage: me TEMPLATES RELABELLINGS OUTDIR ID SEED SECONDS START...     processes with different ID share OUTDIR
#include "core.h"
#include <filesystem>
struct El{int Q=1<<20,T=0,s7=0,rl=0;long use=0;float gain=0;int16_t a[L];int8_t v[L];char org=0;};
map<int,El> ar;int Q,T,rl,s7;int pr[L];char org_;string dir;int id;vector<P> H;
int tb(int t){return t<=12?t:t<=60?12+(t-12)/4:24+(int)(8*log2(t/60.0));}int sb(int s){return s==0?0:1+(int)(1.5*log2((double)s));}
int n5;int key(){n5=0;for(int l=0;l<L;l++)n5+=at[l]>=0&&val[l]<6;return tb(T)*2000+sb(s7+(rl+6)/7)*100+min(n5/3,30);}
bool iw[L+1];void walksinfo(){s7=0;for(int w=0;w<W;w++)iw[w]=wT[w]==7;for(int i=0;i<nS;i++)iw[wk[atg[SP[i]]]]=false;for(int w=0;w<W;w++)s7+=iw[w]; // s7: untouched closed walks of any length, 7 small pieces each
 for(int l=0;l<L;l++)if(at[l]>=0)pr[LP[G[at[l]][val[l]]]]=l;}
void rebuild(){build();walksinfo();}
void full(){Q=0;for(int l=0;l<L;l++)if(at[l]>=0)Q+=8-val[l];T=stateT(&rl);rebuild();}
long ins=0,imp=0,evs=0,acs=0;long mvT[4],mvA[4],mvI[4];int best=1<<20,bQ,bT;const double PX=.435;double fit(int q,int small){return q+PX*small;}/* small pieces: 7 for each untouched 7-row walk, 1 for each loop without a row */
bool insert(){int k=key();auto it=ar.find(k);bool nw=it==ar.end();double f=fit(Q,rl+7*s7);
 int s=ceil(f+T-1e-9);if(s<best){best=s;bQ=Q;bT=T;save(dir+"/best_"+to_string(id)+".sel");if(s<=2835){save(dir+"/LOW_"+to_string(Q)+"_"+to_string(T)+"_"+to_string(id)+".sel");printf("*** low estimate Q %d T %d\n",Q,T);fflush(stdout);}}
 if(!nw){double g=fit(it->second.Q,it->second.rl+7*it->second.s7)+it->second.T-f-T;if(g<0||(g==0&&ur()>.2))return false;El&e=it->second;e.Q=Q;e.T=T;e.s7=s7;e.rl=rl;e.org=org_;for(int l=0;l<L;l++)e.a[l]=at[l]<0?-1:at[l]-32768+0,e.v[l]=at[l]<0?0:val[l];if(g>0){e.use=0;imp++;return true;}return false;}
 El&e=ar[k];e.Q=Q;e.T=T;e.s7=s7;e.rl=rl;e.org=org_;for(int l=0;l<L;l++)e.a[l]=at[l]<0?-1:at[l]-32768,e.v[l]=at[l]<0?0:val[l];ins++;return true;}
void load(const El&e){for(int l=0;l<L;l++){val[l]=e.v[l];at[l]=e.v[l]?(int)e.a[l]+32768:-1;}Q=e.Q;T=e.T;rl=e.rl;org_=e.org;rebuild();}
void readplan(const string&f){fill(at,at+L,-1);ifstream z(f);string s;int v;P p;while(z>>s>>v)if(v){for(int k=0;k<8;k++)p[k]=s[k]-'0';int i=idx(p.data());at[LP[i]]=i;val[LP[i]]=v;}}
int sl[600],oa[600],ov[600],n_;static int tc[L],tk2=0;
void beg(){n_=0;tk2++;}bool put(int s,int v){int l=LP[s];if(tc[l]==tk2)return false;tc[l]=tk2;sl[n_]=l;oa[n_]=at[l];ov[n_++]=val[l];at[l]=s;val[l]=v;return true;}
bool putl(int l,int s,int v){if(tc[l]==tk2)return false;tc[l]=tk2;sl[n_]=l;oa[n_]=at[l];ov[n_++]=val[l];at[l]=s;val[l]=v;return true;}
void und(){for(int i=n_;i--;){at[sl[i]]=oa[i];val[sl[i]]=ov[i];}}
int dcost(int&dr){int d=0;dr=0;for(int i=0;i<n_;i++){d+=(at[sl[i]]<0?0:8-val[sl[i]])-(oa[i]<0?0:8-ov[i]);dr+=(at[sl[i]]<0)-(oa[i]<0);}return d;}
bool mswap(){for(int z=0;z<4000;z++){int l=ri(L),x=at[l];if(x<0)continue;int v=val[l];if(tp[v].empty())continue;auto&t=tp[v][ri(tp[v].size())];if(t.dr>0)continue;if(t.dq>6&&ur()<.7)continue;const P&X=S[x];beg();bool ok=true;int nn=t.r.size();static int g[32],na[32],nv[32];if(nn>32)continue;
  for(int i=0;i<nn&&ok;i++){auto&r=t.r[i];int8_t y[8];for(int k=0;k<8;k++)y[k]=X[r.a[k]];int s=idx(y);g[i]=LP[s];if(r.v==0?at[g[i]]>=0:(at[g[i]]!=s||val[g[i]]!=r.v)){ok=false;break;}if(r.u){for(int k=0;k<8;k++)y[k]=X[r.b[k]];na[i]=idx(y);}else na[i]=-1;nv[i]=r.u;}
  if(!ok)continue;for(int i=0;i<nn;i++)if(!putl(g[i],na[i],nv[i])){ok=false;break;}if(ok)return true;und();n_=0;}return false;}
struct Ar{int h2,v,p,u,c;};
bool mtrip(double A){double rho=2.5+4.5*ur(),tau=.4+2*ur()*ur()*2,again=ur()<.2?.3:0;static int pos[L],wv[L],st=0;static Ar ch[130];static int nd[130];
 for(int z=0;z<400;z++){st++;int l=ri(L);if(at[l]<0)continue;static int stamp[L];int d=0;double cum[130];cum[0]=0;static int wst[L];
  for(;d<120;){nd[d]=l;stamp[l]=st;pos[l]=d;wst[wk[l]]=st;int x=at[l],v=val[l];static Ar op[70];double w[70],tot=0;int m=0;
   for(int v2=1;v2<=8;v2++){int p=G[x][v2],l1=LP[p];if(l1==l||at[l1]<0||p==at[l1])continue;int l2=pr[l1];if(l2==l||l2==l1)continue;int ld=G[at[l1]][val[l1]];for(int u=1;u<=8;u++)if(G[p][u]==ld){int c=v+val[l1]-v2-u;double f=exp(-c/tau);
      if(stamp[l2]==st)f*=30;else if(wst[wk[l2]]==st){if(ur()>again)continue;}else if(cum[d]+c>rho*(d+1)+5)continue;op[m]={l2,v2,p,u,c};w[m++]=f;tot+=f;}}
   if(!m)break;double r=ur()*tot;int i=0;while(i<m-1&&(r-=w[i])>0)i++;ch[d]=op[i];cum[d+1]=cum[d]+op[i].c;d++;int l2=op[i].h2;
   if(stamp[l2]==st){int j=pos[l2],k=d-j;double c=cum[d]-cum[j];if(k<2||c>7*A*(k-1)+4)break;beg();bool ok=true;for(int q=j;q<d&&ok;q++){ok=put(at[nd[q]],ch[q].v);if(ok)ok=put(ch[q].p,ch[q].u);}if(ok)return true;und();n_=0;break;}
   l=l2;}}
 return false;}
bool mcross(){ // a connected part of the difference to another plan
 int k=ri(ar.size());auto it=ar.begin();advance(it,k);const El&e=it->second;const P&g=H[ri(H.size())];static int ba[L],bv[L];fill(ba,ba+L,-1);for(int l=0;l<L;l++)if(e.v[l]){const P&s=S[(int)e.a[l]+32768];int8_t y[8];for(int q=0;q<8;q++)y[q]=g[s[q]];int i=idx(y);ba[LP[i]]=i;bv[LP[i]]=e.v[l];}
 static int uf[L+N];for(int i=0;i<L+N;i++)uf[i]=i;auto fd=[&](int i){while(uf[i]!=i)i=uf[i]=uf[uf[i]];return i;};auto un=[&](int a,int b){uf[fd(a)]=fd(b);};static vector<int> D;D.clear();static char df[L];
 for(int l=0;l<L;l++){df[l]=at[l]!=ba[l]||(at[l]>=0&&val[l]!=bv[l]);if(df[l])D.push_back(l);}if(D.empty()||D.size()>4800)return false;
 for(int l:D){if(at[l]>=0){int y=G[at[l]][val[l]];un(l,L+y);un(l,L+at[l]);}if(ba[l]>=0){int y=G[ba[l]][bv[l]];un(l,L+y);un(l,L+ba[l]);}}
 for(int z=0;z<6;z++){int r=fd(D[ri(D.size())]);beg();bool ok=true;for(int l:D)if(fd(l)==r){if(n_>=240){ok=false;break;}putl(l,ba[l],ba[l]<0?0:bv[l]);}if(ok&&n_)return true;und();n_=0;}return false;}
void dump(){string f=dir+"/ar_"+to_string(id);ofstream o(f+".tmp",ios::binary);for(auto&e:ar){o.write((char*)&e.first,4);o.write((char*)&e.second,sizeof(El));}o.close();rename((f+".tmp").c_str(),(f+".bin").c_str());}
void merge(){for(auto&q:filesystem::directory_iterator(dir)){string f=q.path().string();if(f.size()<4||f.substr(f.size()-4)!=".bin"||f==dir+"/ar_"+to_string(id)+".bin")continue;ifstream z(f,ios::binary);int k;El e;while(z.read((char*)&k,4)&&z.read((char*)&e,sizeof(El))){auto it=ar.find(k);if(it==ar.end()||fit(e.Q,e.rl+7*e.s7)+e.T<fit(it->second.Q,it->second.rl+7*it->second.s7)+it->second.T-1e-9){e.use=0;ar[k]=e;}}}}
int main(int c,char**a){init("/dev/null",a[1]);{ifstream f(a[2]);string s;while(f>>s){P p;for(int k=0;k<8;k++)p[k]=s[k]-'0';H.push_back(p);}}dir=a[3];id=atoi(a[4]);s0=atoi(a[5])*0x9E3779B97F4A7C15ull+1;s1=~s0;for(int i=0;i<30;i++)rn();double sec=atof(a[6]);
 for(int i=7;i<c;i++){readplan(a[i]);full();org_='A'+min(i-7,57);insert();}
 auto t0=chrono::steady_clock::now();auto el=[&]{return chrono::duration<double>(chrono::steady_clock::now()-t0).count();};double nextm=20+id*3,nextp=60;long burst=0;merge();
 while(el()<sec){
  // choose a cell: least used of three; half of the time among the cells within 60 of the best sum
  int bk=-1;long bu=1L<<60;for(int z=0;z<3;z++){auto it=ar.begin();advance(it,ri(ar.size()));if((burst&1)&&z<2&&fit(it->second.Q,it->second.rl+7*it->second.s7)+it->second.T>best+60){it=ar.begin();advance(it,ri(ar.size()));}if(it->second.use<bu){bu=it->second.use;bk=it->first;}}
  El&e=ar[bk];e.use++;load(e);burst++;double Tm=.25*pow(12.,ur()),A=.85+.4*ur();int len=20+ri(150),fail=0;double pt=.15+.4*ur(),pc=.15;
  for(int s=0;s<len&&fail<400;s++){double u=ur();int mv=u<pt?1:u<pt+pc?2:0;mvT[mv]++;n_=0;bool ok=mv==0?mswap():mv==1?mtrip(A):mcross();if(!ok||!n_){fail++;continue;}
   int dr,dq=dcost(dr);double lim=-Tm*log(ur()+1e-300);int ts=0,mv0sw=0;{static int ws[L],wz=0;wz++;for(int i=0;i<n_;i++){int l=sl[i];if(oa[i]<0)continue;int w=wk[l];if(ws[w]!=wz&&iw[w]){ws[w]=wz;ts++;}if(at[l]>=0){int q=LP[G[at[l]][0]];if(at[q]==G[at[l]][0]&&iw[wk[q]]&&ws[wk[q]]!=wz){ws[wk[q]]=wz;mv0sw++;}}}}
   double f0=dq+PX*dr-PX*7*(ts+(ts?0:0))-PX*7*mv0sw;if(f0+A*(1-T)>lim){und();fail++;continue;}int t=fastT(n_,sl,oa,ov);if(!(evs++&0x3ff)){int z,y=stateT(&z);if(y!=t||z!=rl+dr){printf("MISMATCH %d %d move %d\n",y,t,mv);return 1;}}
   if(f0+A*(t-T)>lim){und();fail++;continue;}int s0_=s7;rebuild();if(dq+PX*dr+PX*7*(s7-s0_)+A*(t-T)>lim){und();rebuild();fail++;continue;}mvA[mv]++;acs++;Q+=dq;T=t;rl+=dr;fail=0;if(insert())mvI[mv]++;}
  if(el()>nextm){nextm+=20;dump();merge();}
  if(el()>nextp||el()>=sec){nextp+=60;printf("%4.0fs id %d cells %zu best %d (%d+%d) bursts %ld evals %ld accepted %ld new %ld improved %ld | swaps %ld/%ld/%ld trips %ld/%ld/%ld parts %ld/%ld/%ld\n",el(),id,ar.size(),best,bQ,bT,burst,evs,acs,ins,imp,mvT[0],mvA[0],mvI[0],mvT[1],mvA[1],mvI[1],mvT[2],mvA[2],mvI[2]);fflush(stdout);}}
 dump();if(id==0){merge();map<int,array<int,5>> f;for(auto&q:ar){auto&e=q.second;int b=tb(e.T);double s=fit(e.Q,e.rl+7*e.s7)+e.T;if(!f.count(b)||s<f[b][0])f[b]={(int)ceil(s),e.Q,e.T,e.s7,e.org};}for(auto&q:f)printf("%d+%d s7 %d %c = %d; ",q.second[1],q.second[2],q.second[3],q.second[4],q.second[0]);puts("");}}
