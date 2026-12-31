// every joining path: windows move one letter at a time, meet all pieces, at most WASTE windows wasted. join WORDS WASTE MAXOUT
#include <bits/stdc++.h>
using namespace std;int T;unordered_map<string,int> C;int W;long nodes=0,found=0,mx;int bestc=0;string bs;
void rec(string&s,unsigned mk,int cnt,int waste){nodes++;if(cnt>bestc||(cnt==bestc&&0)){bestc=cnt;bs=s;}if(cnt==T){if(found++<mx)printf("PATH %s waste %d\n",s.c_str(),waste);return;}
 string u=s.substr(s.size()-6);for(char c='0';c<='9';c++){if(u.find(c)!=string::npos)continue;auto it=C.find(u+c);int k=it==C.end()?-1:it->second;bool nw=k>=0&&!(mk>>k&1);if(!nw&&waste>=W)continue;s+=c;rec(s,nw?mk|1u<<k:mk,cnt+nw,waste+!nw);s.pop_back();if(found>=mx)return;}}
int main(int c,char**a){ifstream f(a[1]);string w;int k;while(f>>w>>k){C[w]=k;T=max(T,k+1);}W=atoi(a[2]);mx=atol(a[3]);for(auto&q:C){string s=q.first;rec(s,1u<<q.second,1,0);if(found>=mx)break;}printf("pieces %d waste<=%d nodes %ld paths %ld most pieces met %d by %s\n",T,W,nodes,found,bestc,bs.c_str());}
