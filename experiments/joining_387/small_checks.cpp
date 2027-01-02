// Independent brute-force regression of both optimizers on small subproblems.
#define JOINING_387_RELOCATE_LIBRARY
#include "relocate.cpp"
int direct_cost(const vector<Block>&b,const string&l,const string&r) {
    string last=l;
    int c=0;
    for(const auto &x:b){c+=jump(last,x.visits.front())+int(x.visits.size())-1;last=x.visits.back();}
    return c+jump(last,r);
}
void brute_local(vector<Block>&b,const string&l,const string&r,int at,int&best,bool flex) {
    if(at==int(b.size())) {best=min(best,direct_cost(b,l,r));return;}
    for(int i=at;i<int(b.size());i++){
        swap(b[at],b[i]);
        auto &v=b[at].visits;
        int n=flex&&v.size()==7?7:1;
        for(int j=0;j<n;j++){
            brute_local(b,l,r,at+1,best,flex);
            if(n==7)rotate(v.begin(),v.begin()+1,v.end());
        }
        swap(b[at],b[i]);
    }
}
int main(int argc,char**argv) {
    assert(argc==2);
    string w;ifstream(argv[1])>>w;
    auto b=runs(w);assert(assemble(b)==w);
    int tested=0,planted=0;
    for(int i=1;i<25;i++){
        vector<Block> q(b.begin()+i,b.begin()+i+4);
        string l=b[i-1].visits.back(),r=b[i+4].visits.front();
        reverse(q.begin(),q.end());
        for(bool flexible:{false,true}){
            int brute=INF;const int original=direct_cost(q,l,r);
            brute_local(q,l,r,0,brute,flexible);
            auto result=exact(q,l,r,flexible);
            assert(result.cost==brute);
            planted+=result.cost<original;
            tested++;
        }
    }
    assert(planted>0);
    b.resize(9);
    init(b);
    // Cross-check lookup table on every pair in this test's domain.
    for(const auto &x:variants)for(const auto &y:variants)
        for(const auto &a:x)for(const auto &z:y)
            assert(d(a.last,z.first)==jump(perms[a.last],perms[z.first]));
    int pairs=0;
    for(int a=1;a<7;a++)for(int z=a+1;z<8;z++)for(bool flex:{false,true}){
        Case c=remove_pair(a,z,b.size());
        int best=INF;
        for(int g=0;g+1<int(c.backbone.size());g++)
            for(int h=0;h+1<int(c.backbone.size());h++)
                for(int va=0;va<(flex?int(variants[a].size()):1);va++)
                    for(int vb=0;vb<(flex?int(variants[z].size()):1);vb++)
                        for(bool f:{false,true}){
                            Move m{0,g,h,va,vb,f};
                            int cost=int(spell(a,z,c,m).size())-int(assemble(b).size())+c.saved;
                            best=min(best,cost);
                        }
        auto m=price_pair(a,z,c,flex);
        assert(m.cost==best);
        assert(int(spell(a,z,c,m).size())==int(assemble(b).size())-c.saved+m.cost);
        pairs++;
    }
    cout<<"brute local "<<tested<<" planted improvements "<<planted<<" brute relocation "<<pairs<<"\n";
}
