// Local exact permutation-run rejoining. See report for scope.
#ifdef NDEBUG
#error These experiments require assertions
#endif
#include <algorithm>
#include <array>
#include <cassert>
#include <fstream>
#include <iostream>
#include <map>
#include <numeric>
#include <set>
#include <string>
#include <vector>
using namespace std;
const int N=7, INF=30000;
struct Block { vector<string> visits; };
struct Variant { int b; string first,last,text; int internal; };
int jump(const string&a,const string&b) {
    for(int d=1;d<N;d++) if(a.compare(d,N-d,b,0,N-d)==0)return d;
    return N;
}
string canon_cycle(const string&s) {
    auto i=s.find('0'); return s.substr(i)+s.substr(0,i);
}
vector<Block> runs(const string&w) {
    vector<Block> b; int prev=-2; set<string> hits;
    for(int i=0;i+N<=int(w.size());i++){
        string p=w.substr(i,N), s=p; sort(s.begin(),s.end());
        if(s!="0123456")continue;
        assert(hits.insert(p).second);
        if(i!=prev+1)b.push_back({});
        b.back().visits.push_back(p);prev=i;
    }
    assert(hits.size()==5040);
    return b;
}
string text(const vector<string>&visits) {
    string s=visits.front();
    for(int i=1;i<int(visits.size());i++){
        assert(jump(visits[i-1],visits[i])==1);
        s+=visits[i].back();
    }
    return s;
}
string assemble(const vector<Block>&b) {
    string s=text(b.front().visits);
    for(int i=1;i<int(b.size());i++) {
        int d=jump(b[i-1].visits.back(),b[i].visits.front());
        s+=text(b[i].visits).substr(N-d);
    } return s;
}
struct Result {int cost; vector<Variant> path;};
Result exact(const vector<Block>&blocks,const string&left,const string&right,bool rotate) {
    const int k=blocks.size();
    vector<Variant> vars;
    vector<vector<int>> by(k);
    for(int b=0;b<k;b++){
        auto v=blocks[b].visits;
        for(int i=0;i<(rotate&&v.size()==N?N:1);i++){
            by[b].push_back(vars.size());vars.push_back({b,v.front(),v.back(),text(v),int(v.size())-1});
            std::rotate(v.begin(),v.begin()+1,v.end());
        }
    }
    int m=vars.size(),count=1<<k;
    vector<int> edges(m*m),end(m),start(m);
    for(int i=0;i<m;i++){
        start[i]=jump(left,vars[i].first)+vars[i].internal;
        end[i]=jump(vars[i].last,right);
        for(int j=0;j<m;j++) if(vars[i].b!=vars[j].b)edges[i*m+j]=jump(vars[i].last,vars[j].first)+vars[j].internal;
    }
    vector<short> dp(count*m,INF), parent(count*m,-1);
    for(int i=0;i<m;i++)dp[(1<<vars[i].b)*m+i]=start[i];
    for(int mask=1;mask<count;mask++){
        int remain=(count-1)^mask;
        if(!remain)continue;
        for(int i=0;i<m;i++){
            int old=dp[mask*m+i];if(old==INF)continue;
            for(int x=remain;x;x&=x-1){
                int b=__builtin_ctz(unsigned(x)),target=(mask|(1<<b))*m;
                for(int j:by[b]){
                    int n=old+edges[i*m+j];if(n<dp[target+j]){dp[target+j]=n;parent[target+j]=i;}
                }
            }
        }
    }
    int best=INF,at=-1,mask=count-1;
    for(int j=0;j<m;j++)if(dp[mask*m+j]+end[j]<best){best=dp[mask*m+j]+end[j];at=j;}
    assert(at>=0);
    vector<Variant> path;
    while(at>=0){path.push_back(vars[at]);int prev=parent[mask*m+at];mask^=1<<vars[at].b;at=prev;}
    reverse(path.begin(),path.end());assert(int(path.size())==k&&!mask);
    return {best,path};
}
vector<Block> merged(const vector<Block>&b,int &merged_groups){
    map<string,vector<int>> groups;for(int i=0;i<int(b.size());i++)groups[canon_cycle(b[i].visits[0])].push_back(i);
    vector<Block> c;
    for(auto &[cyc,ix]:groups){
        int n=0;for(int i:ix)n+=b[i].visits.size();
        if(n==7 && ix.size()>1){
            Block q;string p=cyc;for(int j=0;j<N;j++){q.visits.push_back(p);rotate(p.begin(),p.begin()+1,p.end());}
            c.push_back(q);merged_groups++;
        }else for(int i:ix)c.push_back(b[i]);
    }
    return c;
}
string reassemble(const vector<Block>&b,int i,int k,const Result&r){
    vector<Block> c(b.begin(),b.begin()+i);
    for(auto &v:r.path){
        Block a;for(int j=0;j+N<=int(v.text.size());j++)a.visits.push_back(v.text.substr(j,N));
        c.push_back(a);
    }
    c.insert(c.end(),b.begin()+i+k,b.end());
    return assemble(c);
}
#ifndef JOINING_387_LIBRARY
int main(int argc,char**argv){
    if(argc!=4){cerr<<"usage: rejoin WORD K OUTPREFIX\n";return 2;}
    string w;ifstream(argv[1])>>w;int k=stoi(argv[2]);assert(k>=2&&k<=12);
    auto b=runs(w);assert(assemble(b)==w);int base_best=w.size(),flex_best=w.size(),merge_best=w.size();
    int n=0,base_better=0,flex_better=0,merge_better=0,merge_cases=0,flex_over_base=0,flex_ties=0;
    for(int i=1;i+k<int(b.size());i++){
        vector<Block> window(b.begin()+i,b.begin()+i+k);
        string l=b[i-1].visits.back(),r=b[i+k].visits.front();
        int original=0;string prev=l;
        for(auto &a:window){original+=jump(prev,a.visits.front())+int(a.visits.size())-1;prev=a.visits.back();}
        original+=jump(prev,r);n++;
        auto a=exact(window,l,r,false), f=exact(window,l,r,true);
        assert(a.cost<=original&&f.cost<=a.cost);
        auto check=[&](const Result &z,int&best,const string&tag){
            int length=int(w.size())-original+z.cost;
            if(length<best){
                string s=reassemble(b,i,k,z);assert(int(s.size())==length);
                set<string> seen;
                for(int j=0;j+N<=int(s.size());j++){string p=s.substr(j,N),q=p;sort(q.begin(),q.end());if(q=="0123456")seen.insert(p);}
                assert(seen.size()==5040);
                ofstream(string(argv[3])+"."+tag+".txt")<<s<<"\n";
                best=length;cerr<<tag<<" "<<length<<" window "<<i<<" original "<<original<<" new "<<z.cost<<"\n";
            }
            return length<int(w.size());
        };
        base_better+=check(a,base_best,"fixed");flex_better+=check(f,flex_best,"flex");
        flex_over_base+=f.cost<a.cost;flex_ties+=f.cost==original;
        int groups=0;auto m=merged(window,groups);
        if(groups){merge_cases++;auto z=exact(m,l,r,true);merge_better+=check(z,merge_best,"merge");}
    }
    cout<<"runs "<<b.size()<<" k "<<k<<" cases "<<n<<" fixed "<<base_best<<" "<<base_better<<" flex "<<flex_best<<" "<<flex_better<<" flex_over_fixed "<<flex_over_base<<" ties "<<flex_ties<<" merged "<<merge_best<<" "<<merge_better<<" merged_cases "<<merge_cases<<"\n";
}
#endif
