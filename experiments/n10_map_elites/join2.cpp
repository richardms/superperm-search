// joining parts of excess <= W: most pieces met by an open path (letters - (pieces-1) = excess) and by a closed cycle (letters - (pieces-1) = excess). join2 WORDS W
// A joining = one path (maybe empty) + cycles that share pieces; it needs sum(pieces-1) >= T-1 and total letters = sum(pieces-1) + sum(excess).
#include <bits/stdc++.h>
using namespace std;int T,W;unordered_map<string,int> C;int op[20],cl[20];string ex[20];
void rec(string&s,unsigned mk,int cnt,int w){if(cnt>op[w])op[w]=cnt;
 string u=s.substr(s.size()-6);int len=s.size()-7; // len letters so far
 for(char c='0';c<='9';c++){if(u.find(c)!=string::npos)continue;string v=u+c;
  if(v.compare(0,7,s,0,7)==0){int e=len+1-(cnt-1);if(e<=W&&cnt>cl[e]){cl[e]=cnt;ex[e]=s;}}
  auto it=C.find(v);int k=it==C.end()?-1:it->second;bool nw=k>=0&&!(mk>>k&1);if(!nw&&w>=W)continue;s+=c;rec(s,nw?mk|1u<<k:mk,cnt+nw,w+!nw);s.pop_back();}}
int main(int c,char**a){ifstream f(a[1]);string w;int k;while(f>>w>>k){C[w]=k;T=max(T,k+1);}W=atoi(a[2]);
 for(auto&q:C){string s=q.first;rec(s,1u<<q.second,1,0);}
 for(int i=1;i<=W;i++){op[i]=max(op[i],op[i-1]);cl[i]=max(cl[i],cl[i-1]);}
 vector<int> g(W+1,0);for(int i=0;i<=W;i++)for(int j=1;j<=i;j++)if(cl[j])g[i]=max(g[i],g[i-j]+cl[j]-1);
 int b=0;for(int i=0;i<=W;i++)b=max(b,op[i]-1+g[W-i]);
 printf("T %d excess<=%d | path pieces",T,W);for(int i=0;i<=W;i++)printf(" %d",op[i]);printf(" | cycle pieces");for(int i=0;i<=W;i++)printf(" %d",cl[i]);printf(" | joins at most %d of %d needed -> %s\n",b,T-1,b>=T-1?"MAYBE":"impossible");}
