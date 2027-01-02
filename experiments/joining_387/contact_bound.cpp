// Contact-only joining relaxation, fixed orientation, one open string and any rounds.
// No assertion that a contact cover builds a valid word.
#ifdef NDEBUG
#error These experiments require assertions
#endif
#include <algorithm>
#include <array>
#include <cassert>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
using namespace std;
constexpr int INF=1000, P=64;
int power(int a,int b){return b? a*power(a,b-1):1;}
int code(const string&s){int a=0;for(char x:s)a=a*7+x-'0';return a;}
bool distinct(int a,int len){int bits=0;for(int i=0;i<len;i++){int x=a%7;a/=7;if(bits&(1<<x))return false;bits|=1<<x;}return true;}
vector<int> touch[7];
int allowed(int mask,int hits,bool one,vector<int>&out) {
    out.clear();int free=hits&~mask;
    if(!one||!free){out.push_back(mask|hits);return 0;}
    for(int x=free;x;x&=x-1)out.push_back(mask|(x&-x));
    return 0;
}
int solve(bool norepeat,bool one){
    vector<int> open(P,INF),round(P,INF);
    // At most five trailing letters are needed before appending a letter.
    vector<unsigned long long> state(power(7,5)),next(state.size());
    vector<int> out;
    for(int v=0;v<power(7,4);v++){int m=touch[4][v];state[v]|=1ull<<m;open[m]=0;}
    for(int j=1;j<=7;j++){
        fill(next.begin(),next.end(),0);
        for(int v=0;v<int(state.size());v++)for(auto bits=state[v];bits;bits&=bits-1){
            int m=__builtin_ctzll(bits);
            for(int a=0;a<7;a++){
                int v6=v*7+a,v5=v6%power(7,5),v4=v5%power(7,4);
                if(norepeat&&!distinct(v5,5))continue;
                int t=touch[4][v4]|touch[5][v5];
                if(j>1)t|=touch[6][v6];
                allowed(m,t,one,out);
                for(int n:out){next[v5]|=1ull<<n;open[n]=min(open[n],j);}
            }
        }
        state.swap(next);
    }
    // Rounds of up to seven letters: enumerate all circular words. This includes arbitrary repeated symbols.
    for(int l=4;l<=7;l++)for(int a=0;a<power(7,l);a++){
        array<int,7> x{};int z=a;for(int i=l-1;i>=0;i--){x[i]=z%7;z/=7;}
        int hits=0;bool valid=true;unsigned long long masks=1;
        for(int j=0;j<l;++j){
            int t=0;
            for(int k=4;k<=min(l,6);k++){
                int c=0;
                for(int h=0;h<k;h++)c=c*7+x[(j+1-k+h+l)%l];
                if(norepeat&&k==5&&!distinct(c,5)){valid=false;break;}
                if(k>=4)t|=touch[k][c];
            }
            if(!valid)break;
            hits|=t;
            if(one){
                unsigned long long mnext=0;
                for(auto b=masks;b;b&=b-1){allowed(__builtin_ctzll(b),t,true,out);for(int q:out)mnext|=1ull<<q;}
                masks=mnext;
            }
        }
        if(!valid)continue;
        if(!one)round[hits]=min(round[hits],l);
        else for(auto b=masks;b;b&=b-1){int m=__builtin_ctzll(b);round[m]=min(round[m],l);}
    }
    // Ignore connectivity of the joining strings, only cover each skeleton piece.
    vector<int> best=open;
    for(int i=0;i<P;i++)for(int m=0;m<P;m++)if((i|m)!=i)
        best[i|m]=min(best[i|m],best[i]+round[m]);
    cout<<"no_early_repeat "<<norepeat<<" one_contact "<<one<<" relaxed "<<best[P-1]<<" open_only "<<open[P-1]<<"\n";
    return best[P-1];
}
int main(int argc,char**argv){
    assert(argc==2);
    for(int i=4;i<=6;i++)touch[i].assign(power(7,i),0);
    ifstream f(argv[1]);string s;int m;
    while(f>>s>>m){assert(s.size()>=4&&s.size()<=6&&m>0&&m<P);touch[s.size()][code(s)]=m;}
    assert(solve(false,false)<=7);solve(true,false);solve(false,true);
}
