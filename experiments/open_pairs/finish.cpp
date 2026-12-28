// finish.cpp  -  can a main path from open_pairs be finished at 5,904?
//
// First the main alone: weights as in (g) of open_pairs.cpp, with more rounds.  Most long mains leave no room and stop here.
// Then every set of seven complete supports that forms a forest with the main, with new weights after each of the first
// DEEP supports, then B pure loops (B from options.txt) and one ordinary closed companion of t = 97-r-B rows through all
// that is left (ring.hpp).
// Companions with a four (y = 1) are NOT looked for; options.txt marks the pairs that have such options with "four".
//
// usage: finish MAINS THREADS OUTDIR CHUNK [options.txt [chain.txt]]    MAINS: lines "r:m word"; one output file per CHUNK mains,
// files already there are skipped.  LEAD lines: a finish.  OPEN lines: a search that reached its cap (CAP, default 5e6 rows).
// env DEEP=n: weights after the first n supports (default 2).  LOOK=n: a companion search of more than n rows gets
// weights for its own set of seven (default 300).
// env DUMP=1 lists every companion search (TRY lines, for check_rings.py).
// env SETS=1 only counts the seven-support forests, without weights (for the comparison with check_sets.py).
#define main walk_main
#include "open_pairs.cpp"
#undef main
struct B12{ u64 w[12]; };
static B12 S[504], Ci[840];
static u64 capn=5000000; static int setsonly=0, dump=0, deepest=2; static u64 look=300;
static int sh(const B12&a,const B12&b){int n=0;for(int i=0;i<12;i++)n+=__builtin_popcountll(a.w[i]&b.w[i]);return n;}
#include "ring.hpp"
struct F{
  B12 comp[12][12]; int nc[12], ch[7], r=0; unsigned optB=0; float lw[12][720]; Ring co; string lines;
  u64 sets=0, room7=0, tried=0, rows=0, lps=0, leads=0, open=0;
  bool place(int k,const B12&s){                        // component k+1 = component k and one more piece, if no cycle closes
    for(int c=0;c<nc[k];c++)if(sh(s,comp[k][c])>1)return false;
    B12 n=s; int m=0; for(int c=0;c<nc[k];c++)if(sh(s,comp[k][c]))for(int i=0;i<12;i++)n.w[i]|=comp[k][c].w[i]; else comp[k+1][m++]=comp[k][c];
    comp[k+1][m++]=n; nc[k+1]=m; return true; }
  Weights wt; uint8_t vv[720];
  // weights on what level lv leaves, for `left` rows and loops and 7-lv more of the supports U (none at lv > 6)
  bool room(int lv,int left,vector<int>&U){
    B12 u{}; for(int c=0;c<nc[lv];c++)for(int i=0;i<12;i++)u.w[i]|=comp[lv][c].w[i]; for(int c=0;c<720;c++)vv[c]=u.w[c>>6]>>(c&63)&1;
    int used; float lim=float(left)+.01f; wt.K=lv<7?7-lv:0; float b=wt.run(vv,U.data(),int(U.size()),lv<7?100:200,lim,used,.15f); lps++; if(b>lim)return false;
    memcpy(lw[lv],wt.bw,sizeof wt.bw); if(lv>6)return true;
    // a support that falls short of the largest by more than all of them may
    const float*W=lw[lv]; float sum=0,big=0; for(int x=0;x<720;x++)sum+=W[x]; vector<float> t(U.size()); for(size_t a=0;a<U.size();a++){ for(int k=0;k<30;k++)t[a]+=W[scl[U[a]][k]]; big=max(big,t[a]); }
    float may=float(wt.K)*big-(sum-lim)+1e-3f; size_t y=0; for(size_t a=0;a<U.size();a++)if(big-t[a]<=may)U[y++]=U[a]; U.resize(y); return int(y)>=wt.K; }
  bool fits(int k,int s)const{ for(int c=0;c<nc[k];c++)if(sh(S[s],comp[k][c])>1)return false; return true; }
  string what(){ string h; for(int i=0;i<7;i++)h+=" "+to_string(ch[i]); return h; }
  void companions(){                                    // every number of loops that the options allow
    // first with the weights at hand, then, if that takes long, with weights for this very set
    int own=0; for(int b=0;b<3;b++)if(optB>>b&1){ tried++; bool ok=co.run(comp[7],nc[7],97-r-b,b,lw[7],own?capn:look); rows+=co.rows;
      if(co.over&&!own){ vector<int> N; own=room(7,97-r,N)?1:2; if(own==1){ ok=co.run(comp[7],nc[7],97-r-b,b,lw[7],capn); rows+=co.rows; } }
      if(own==2)return;
      if(dump)lines+="TRY rows "+to_string(co.rows)+what()+" B "+to_string(b)+"\n";
      if(co.over){ open++; lines+="OPEN"+what()+" B "+to_string(b)+"\n"; }
      else if(ok){ leads++; lines+="LEAD"+what()+" loops"; for(int k:co.lps)lines+=" "+to_string(k); lines+=" ring"; for(auto[p,l]:co.path)lines+=" "+to_string(p)+"/"+to_string(l); lines+="\n"; } } }
  void go(int k,const vector<int>&U){                    // k supports are placed, U: those that may follow
    if(k==7){ sets++; if(!setsonly){ room7++; companions(); } return; }
    for(size_t a=0;a+size_t(7-k)<=U.size();a++){ if(!place(k,S[U[a]]))continue; ch[k]=U[a];
      vector<int> N; for(size_t b=a+1;b<U.size();b++)if(fits(k+1,U[b]))N.push_back(U[b]); if(N.size()<size_t(6-k))continue;
      if(!setsonly){ if(k<deepest){ if(!room(k+1,97-r,N))continue; } else memcpy(lw[k+1],lw[k],sizeof lw[k]); } go(k+1,N); } }
};
int main(int c,char**v){
  need(c>=5,"usage: finish MAINS THREADS OUTDIR CHUNK [options.txt]"); if(getenv("CAP"))capn=strtoull(getenv("CAP"),nullptr,10); setsonly=getenv("SETS")!=nullptr; dump=getenv("DUMP")!=nullptr; if(getenv("DEEP"))deepest=atoi(getenv("DEEP")); if(getenv("LOOK"))look=u64(atoi(getenv("LOOK")));
  build(); for(int s=0;s<504;s++)for(int i=0;i<12;i++)S[s].w[i]=sup[s].w[i]; for(int k=0;k<840;k++)for(int l=0;l<6;l++)Ci[k].w[circ[k][l]>>6]|=1ull<<(circ[k][l]&63);
  { ifstream f(c>6?v[6]:"chain.txt"); int k=0; while(k<600&&f>>hmin[k])k++; need(k>96,"no chain row"); }
  map<string,unsigned> OB; { ifstream f(c>5?v[5]:"options.txt"); string k,rest; unsigned b; while(f>>k>>b){ getline(f,rest); if(b>0&&b<8)OB[k]=b; } } need(!OB.empty(),"no options");
  vector<string> Ls; { ifstream f(v[1]); string s; while(getline(f,s))if(!s.empty())Ls.push_back(s); } string dir=v[3]; filesystem::create_directories(dir);
  size_t chunk=size_t(atoi(v[4])), n=(Ls.size()+chunk-1)/chunk; atomic<size_t> nx{0}; vector<thread> P; auto t0=chrono::steady_clock::now(); atomic<u64> leads{0},open{0},alive{0};
  for(int k=0;k<atoi(v[2]);k++)P.emplace_back([&]{ for(;;){ size_t b=nx++; if(b>=n)break; string name=dir+"/f"+to_string(b)+".txt"; if(filesystem::exists(name))continue; string out;
    map<string,array<u64,7>> R;
    for(size_t i=b*chunk;i<min(Ls.size(),(b+1)*chunk);i++){ const string&s=Ls[i]; size_t sp=s.find(' '); string key=s.substr(0,sp), wd=s.substr(sp+1); auto it=OB.find(key); need(it!=OB.end(),"pair without options");
      auto w=make_unique<Walk>(); auto f=make_unique<F>(); int r=atoi(key.c_str()), row=0, cnt=0, p=0; B12 m{}; f->r=r; f->optB=it->second;
      for(size_t j=0;j<wd.size();){ int l=wd[j++]-'0'; need(l>=1&&l<=6,"word"); row++; for(int x=0;x<l;x++){ int cc=RC[p][x]; need(!w->vis[cc],"class repeats"); w->mark(cc); m.w[cc>>6]|=1ull<<(cc&63); cnt++; }
        w->wp[row]=p; w->wl[row]=l; int q=RQ[p][l-1], jn=0; if(j<wd.size()&&wd[j]=='['){ for(int y=1;y<5;y++)if(wd.compare(j+1,3,jname[y])==0)jn=y; need(jn>0,"join"); j+=5; } if(j<wd.size())p=j3[jn][q]; }
      need(row==r&&key==to_string(r)+":"+to_string(cnt),"word and pair differ");
      f->comp[0][0]=m; f->nc[0]=1; w->valid=0; w->space(r); vector<int> U(w->V,w->V+w->nv);
      if(U.size()>=7&&(setsonly||(w->keep(r)&&f->room(0,97-r,U)))){ alive++; f->go(0,U); }
      auto&a=R[key]; u64 g[7]={1,f->sets,f->lps,f->tried,f->rows,f->leads,f->open}; for(int y=0;y<7;y++)a[size_t(y)]+=g[y]; leads+=f->leads; open+=f->open; if(!f->lines.empty())out+="MAIN "+s+"\n"+f->lines; }
    string head; for(auto&[k2,a]:R){ head+=k2; const char*nm[7]={"mains","sets","weighed","tried","rows","leads","open"}; for(int y=0;y<7;y++)head+=string(" ")+nm[y]+" "+to_string(a[size_t(y)]); head+="\n"; }
    save(name,head+out+"END\n"); } });
  for(auto&t:P)t.join(); printf("%zu mains, %llu with room, leads %llu, open %llu, %.1f s\n",Ls.size(),(unsigned long long)alive,(unsigned long long)leads,(unsigned long long)open,chrono::duration<double>(chrono::steady_clock::now()-t0).count());
}
