// cheap round trips (joins) of a symmetric plan and which parts (walks after all free exchanges) they connect.
// dfsj PLAN TPL DMAX CMAX RHO A NODES GROUP     trip step: row x keeps its start and takes another length, the loop it lands on gets a new start. Starts: one loop per orbit of GROUP.
#include "core.h"
struct Op{int l2,l1,c,v2,p,u;};vector<vector<Op>> ops;int pr[L],pt_[L],np;double RHO,AA;int DM,CM;long nod=0,NL;bool used_[L];int st;vector<pair<int,int>> path;map<vector<short>,pair<int,int>> E;map<vector<short>,vector<array<int,4>>> EP;
void leaf(int c,int d){ // rebuild the touched walks
 static int sa[200],sv_[200],sl_[200];int m=0;for(auto&q:path){auto&o=ops[q.first][q.second];sl_[m]=q.first;sa[m]=at[q.first];sv_[m++]=val[q.first];sl_[m]=o.l1;sa[m]=at[o.l1];sv_[m++]=val[o.l1];}
 for(auto&q:path){auto&o=ops[q.first][q.second];val[q.first]=o.v2;at[o.l1]=o.p;val[o.l1]=o.u;}
 // walks after the change through touched loops: collect parts met by each
 static int seen[L],sk=0;sk++;static int ML_=getenv("MINL")?atoi(getenv("MINL")):40;bool shortw=false;vector<vector<short>> gr;for(int i=0;i<m;i++){int l=sl_[i];if(seen[l]==sk)continue;set<short> s;int y=l,k=0;do{seen[y]=sk;s.insert(pt_[y]);y=LP[G[at[y]][val[y]]];}while(y!=l&&++k<L);if(k+1<ML_)shortw=true;gr.push_back(vector<short>(s.begin(),s.end()));}
 vector<array<int,4>> ch;for(int i=0;i<m;i++)ch.push_back({sa[i],sv_[i],at[sl_[i]],val[sl_[i]]});
 for(int i=m;i--;){at[sl_[i]]=sa[i];val[sl_[i]]=sv_[i];}
 {static int FR=getenv("FR")?atoi(getenv("FR")):1;set<int> wb;for(int i=0;i<m;i++)wb.insert(wk[sl_[i]]);/* walks before */int lost=(int)gr.size();if(lost>FR||shortw)return;}
 for(auto&g:gr)if(g.size()>1){auto it=E.find(g);if(it==E.end()||c<it->second.first){E[g]={c,d};EP[g]=ch;}}}
bool uw[L];int pc[L];static uint32_t rs_=12345;
void rec(int l,int d,int c,int np_){if(++nod>NL)return;static double JT=getenv("JIT")?atof(getenv("JIT")):0;for(size_t k=0;k<ops[l].size();k++){auto&o=ops[l][k];int c2=c+o.c;if(c2>CM)break;if(JT>0){rs_^=rs_<<13;rs_^=rs_>>17;rs_^=rs_<<5;if((rs_&1023)<JT*1024)continue;}if(o.l1==l||used_[o.l1])continue;
  int w=wk[o.l1];if(o.l2==st){if(d+1>=2&&c2<=RHO*(np_-1)&&np_>1){path.push_back({l,(int)k});leaf(c2,d+1);path.pop_back();}continue;}if(uw[w]||d+1>=DM||used_[o.l2]||o.l2==o.l1)continue;
  int q=pt_[o.l1];int n2=np_+(pc[q]==0);if(c2>RHO*(n2-1)+AA)continue;
  uw[w]=true;pc[q]++;used_[o.l1]=used_[o.l2]=true;path.push_back({l,(int)k});rec(o.l2,d+1,c2,n2);path.pop_back();used_[o.l1]=used_[o.l2]=false;pc[q]--;uw[w]=false;if(nod>NL)return;}}
int main(int c,char**a){init(a[1],a[2]);DM=atoi(a[3]);CM=atoi(a[4]);RHO=atof(a[5]);AA=atof(a[6]);NL=atol(a[7]);vector<P> H;{ifstream f(a[8]);string s;while(f>>s){P q;for(int i=0;i<K;i++)q[i]=s[i]-'0';H.push_back(q);}}
 for(int l=0;l<L;l++)pr[LP[G[at[l]][val[l]]]]=l;build();vector<int> uf(W);iota(uf.begin(),uf.end(),0);function<int(int)> fd=[&](int i){return uf[i]==i?i:uf[i]=fd(uf[i]);};
 for(int l=0;l<L;l++)for(auto&t:tp[val[l]])if(t.dq==0&&t.r.size()<=8){const P&X=S[at[l]];int g[8];bool ok=true;for(size_t i=0;i<t.r.size()&&ok;i++){int8_t y[K];for(int k=0;k<K;k++)y[k]=X[t.r[i].a[k]];int s=idx(y);g[i]=LP[s];ok=at[g[i]]==s&&val[g[i]]==t.r[i].v;}if(ok)for(size_t i=1;i<t.r.size();i++)uf[fd(wk[g[i]])]=fd(wk[g[0]]);}
 map<int,int> id;vector<int> sz;for(int l=0;l<L;l++){int r=fd(wk[l]);if(!id.count(r)){int z=id.size();id[r]=z;sz.push_back(0);}pt_[l]=id[r];sz[id[r]]++;}np=id.size();
 ops.resize(L);long no=0;for(int l=0;l<L;l++){int x=at[l],v=val[l];for(int v2=1;v2<=K;v2++){int p=G[x][v2],l1=LP[p];if(l1==l||p==at[l1])continue;int l2=pr[l1],ld=G[at[l1]][val[l1]];if(l2==l)continue;for(int u=1;u<=K;u++)if(G[p][u]==ld)ops[l].push_back({l2,l1,v+val[l1]-v2-u,v2,p,u});}rs_=getenv("SD")?atoi(getenv("SD"))*7919+1:12345;sort(ops[l].begin(),ops[l].end(),[](const Op&x,const Op&y){return x.c<y.c;});no+=ops[l].size();}
 vector<bool> dn(L,false);int ns=0,fin=0;long tot=0;for(int l=0;l<L;l++)if(!dn[l]){for(auto&g:H){int8_t y[K];for(int k=0;k<K;k++)y[k]=g[S[at[l]][k]];dn[LP[idx(y)]]=true;}st=l;ns++;tot+=nod;nod=0;fill(used_,used_+L,false);used_[l]=true;fill(uw,uw+W,false);uw[wk[l]]=true;memset(pc,0,sizeof pc);pc[pt_[l]]=1;rec(l,0,0,1);if(nod<=NL)fin++;}tot+=nod;
 // images of the found sets under the group
 vector<int> rl(np,-1);for(int l=0;l<L;l++)if(rl[pt_[l]]<0)rl[pt_[l]]=l;set<pair<int,vector<short>>> A;for(auto&e:E)for(auto&g:H){vector<short> v;for(short q:e.first){int8_t y[K];for(int k=0;k<K;k++)y[k]=g[S[at[rl[q]]][k]];v.push_back(pt_[LP[idx(y)]]);}sort(v.begin(),v.end());v.erase(unique(v.begin(),v.end()),v.end());if(v.size()>1)A.insert({e.second.first,v});}
 // keep the cheapest of equal sets
 map<vector<short>,int> M;for(auto&e:A){auto it=M.find(e.second);if(it==M.end())M[e.second]=e.first;}
 printf("# parts %d sizes",np);for(int s:sz)printf(" %d",s);printf(" | ops %ld starts %d finished %d nodes %ld sets %zu\n",no,ns,fin,tot,M.size());for(auto&e:M){printf("%d",e.second);for(short q:e.first)printf(" %d",q);puts("");} // concrete joins with all images: argument 9 file, argument 10 largest cost per link
 if(c>9){ofstream o(a[9]);double mx=atof(a[10]);long n=0;auto ss=[&](const int8_t*y){string s;for(int k=0;k<K;k++)s+=char('0'+y[k]);return s;};for(auto&e:E)if(e.second.first<=mx*(e.first.size()-1)){set<string> im;for(auto&g:H){vector<string> z;for(auto&r:EP[e.first]){int8_t y[K],w[K];for(int k=0;k<K;k++)y[k]=g[S[r[0]][k]],w[k]=g[S[r[2]][k]];z.push_back(ss(y)+char('0'+r[1])+ss(w)+char('0'+r[3]));}sort(z.begin(),z.end());string s;for(auto&q:z)s+=" "+q;if(im.insert(s).second){o<<e.second.first<<" "<<z.size()<<s<<" |";set<short> v;for(short q:e.first){int8_t y[K];for(int k=0;k<K;k++)y[k]=g[S[at[rl[q]]][k]];v.insert(pt_[LP[idx(y)]]);}for(short q:v)o<<" "<<q;o<<"\n";n++;}}}
  // free exchanges
  for(auto&tv:tp)for(auto&t:tv)if(t.dq==0&&t.r.size()<=8)for(int l=0;l<L;l++){if(val[l]!=t.r[0].v)continue;const P&X=S[at[l]];vector<string> z;bool ok=true;for(auto&r:t.r){int8_t y[K],w[K];for(int k=0;k<K;k++)y[k]=X[r.a[k]],w[k]=X[r.b[k]];int s=idx(y);if(at[LP[s]]!=s||val[LP[s]]!=r.v){ok=false;break;}z.push_back(ss(y)+char('0'+r.v)+ss(w)+char('0'+r.u));}if(!ok)continue;sort(z.begin(),z.end());static set<string> F;string s;for(auto&q:z)s+=" "+q;if(F.insert(s).second){o<<"0 "<<z.size()<<s<<"\n";n++;}}
  fprintf(stderr,"joins written %ld\n",n);}}
