// tile orbits under a group as columns of a set partition. usage: cols GROUP TYPES MAXSCORE OUT
#include "core.h"
static bool DUP=getenv("DUP");
int main(int c,char**a){{ofstream f("/tmp/empty_tpl");}init("/dev/null","/tmp/empty_tpl");vector<P> H;{ifstream f(a[1]);string s;while(f>>s){P q;for(int i=0;i<8;i++)q[i]=s[i]-'0';H.push_back(q);}}int h=H.size();
 vector<int> rep(N,-1),lo(L,-1);vector<int> reps;for(int i=0;i<N;i++)if(rep[i]<0){for(auto&g:H){P q;for(int k=0;k<8;k++)q[k]=g[S[i][k]];rep[idx(q.data())]=i;}reps.push_back(i);}
 vector<int> sz(L,0);int no=0;for(int i=0;i<N;i++)if(lo[LP[i]]<0){int k=0;for(auto&g:H){P q;for(int j=0;j<8;j++)q[j]=g[S[i][j]];int l=LP[idx(q.data())];if(lo[l]<0){lo[l]=no;k++;}}sz[no++]=k;}
 map<pair<vector<short>,int>,tuple<int,int,int,int,string>> D;double sc=atof(a[3]);ifstream f(a[2]);string line;long tot=0;
 while(getline(f,line)){istringstream z(line);double s;int len,q,k;string u;z>>s>>len>>q>>k>>u;if(s>sc)continue;int m=u.size();
  for(int x0:reps){int x=x0;vector<short> v;v.reserve(len);bool ok=true;int st=0;static int cnt[L];static int mk2[L],t2=0;t2++;int first=0;
   for(int i=0;i<len;i++){if(i&&i%m==0&&0)break;int o=lo[LP[x]];if(sz[o]!=h){ok=false;break;}if(mk2[o]!=t2){mk2[o]=t2;cnt[o]=0;v.push_back(o);}cnt[o]++;if(i%m==0&&rep[x]==rep[x0])st++;if(i%m==0&&i&&rep[x]<rep[x0]){ok=false;break;}x=G[x][u[i%m]-'0'];}
   if(!ok)continue;for(short o:v)if(cnt[o]!=st){ok=false;break;}if(!ok)continue;tot++;sort(v.begin(),v.end());auto&d=D[{v,DUP?x0*100000+(int)(hash<string>()(u)%99991):0}];int W=h/st,Q=q*W;if(get<0>(d)==0||Q*1e0+4*W<get<0>(d)+4*get<1>(d))d={Q,W,x0,len,u};}}
 ofstream o(a[4]);o<<no<<" "<<h<<"\n";for(auto&d:D){auto&[Q,W,x,len,u]=d.second;o<<Q<<" "<<W<<" ";for(int k=0;k<8;k++)o<<char('0'+S[x][k]);o<<" "<<len<<" "<<u;for(short v:d.first.first)o<<" "<<v;o<<"\n";}
 int bad=0;for(int i=0;i<no;i++)bad+=sz[i]!=h;printf("%s order %d orbits %d bad %d placements %ld columns %zu\n",a[1],h,no,bad,tot,D.size());}
