// n = 11 word (letters 0-9A) -> check of all permutations and plan (row per loop of 9 letters). ex WORD [OUT]
#include <bits/stdc++.h>
using namespace std;const int n=11,K=9;string w;long F[12];
long rk(const uint8_t*p,int m){unsigned u=0;long r=0;for(int i=0;i<m;i++){int c=p[i];r+=(c-__builtin_popcount(u&((1u<<c)-1)))*F[m-1-i];u|=1u<<c;}return r;}
struct Sl{uint8_t b[10],d;int m;};
int main(int c,char**a){F[0]=1;for(int i=1;i<12;i++)F[i]=F[i-1]*i;{ifstream f(a[1]);f>>w;}size_t N=w.size();vector<uint8_t> u(N);for(size_t i=0;i<N;i++){u[i]=w[i]=='A'?10:w[i]-'0';if(u[i]>10){puts("bad");return 1;}}
 long tot=0,best=-1;int br=0,bS=0,bZ=0;vector<uint8_t> bv;
 for(int rev=0;rev<2;rev++){if(rev)reverse(u.begin(),u.end());vector<bool> s(rev?0:F[11],false);long d=0,win=0;int last[11];fill(last,last+11,-1);long lo=0;vector<Sl> sl;long pp=-9,ca=-1,cb=-9;map<int,long> st;bool have=false;long prev=-100;Sl cur;long curend=0;
  auto cyc=[&](long A,long B){uint8_t e=u[A+10];if(have&&A-curend==2&&e==cur.d){cur.m++;curend=B;}else{if(have)sl.push_back(cur);for(int i=0;i<10;i++)cur.b[i]=u[A+i];cur.d=e;cur.m=1;curend=B;have=true;}};
  for(size_t i=0;i<N;i++){int x=u[i];lo=max(lo,(long)last[x]+1);last[x]=i;if((long)i-lo+1>=n){long p=i-10;win++;if(!rev){long r=rk(&u[p],11);if(!s[r]){s[r]=true;d++;}if(prev>=0)st[p-prev]++;prev=p;}if(p==cb+1)cb=p;else{if(ca>=0)cyc(ca,cb);ca=cb=p;}}}
  cyc(ca,cb);sl.push_back(cur);if(!rev){printf("letters %zu permutations %ld of %ld windows %ld steps",N,d,F[11],win);for(auto&q:st)printf(" %d:%ld",q.first,q.second);puts("");}
  long cn[11]={};for(auto&q:sl)cn[q.d]++;
  for(int S=0;S<11;S++)if(cn[S]*4>(long)sl.size())for(int Z=0;Z<11;Z++)if(Z!=S){vector<uint8_t> V(F[8]*90,0);
   auto mp=[&](int x){return x-(x>S)-(x>Z);};
   for(auto&q:sl)if(q.d==S){int j=0;while(q.b[j]!=Z)j++;uint8_t x[9];for(int i=0,k=0;i<10;i++)if(i!=j)x[k++]=mp(q.b[i]);int z=0;while(x[z])z++;uint8_t y[8];for(int i=1;i<9;i++)y[i-1]=x[(z+i)%9]-1;long L=rk(y,8);
     for(int v:{q.m,q.m-1})if(v>=1&&v<=K&&q.m==v+(j<v?1:0))V[L*90+((9-z)%9)*10+v]++;}
   long sc=0;for(long L=0;L<F[8];L++)sc+=*max_element(&V[L*90],&V[L*90]+90)>=7;if(sc>best){best=sc;br=rev;bS=S;bZ=Z;bv=V;}}}
 int weak=0;long Q=0,rows=0;map<int,int> vc;ofstream o(c>2?a[2]:"/dev/null");string p="12345678";long L=0;do{auto it=max_element(&bv[L*90],&bv[L*90]+90);int k=it-&bv[L*90],cnt=*it;string x="0"+p;if(cnt>=4){int r=k/10,v=k%10;rotate(x.begin(),x.begin()+r,x.end());o<<x<<" "<<v<<"\n";Q+=K-v;rows++;vc[v]++;weak+=cnt<8;}else{o<<x<<" 0\n";vc[0]++;}L++;}while(next_permutation(p.begin(),p.end()));
 printf("reversed %d fixed %d %d clear rows %ld rows %ld weak %d Q %ld J %ld rows by length",br,bS,bZ,best,rows,weak,Q,(long)N-43908488-Q);for(auto&q:vc)printf(" %d:%d",q.first,q.second);puts("");}
