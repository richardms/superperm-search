// finish.cpp  -  can a main path from open_pairs be finished at 5,904?
//
// For every main: every set of seven complete supports that forms a forest with it, then every choice of B pure loops
// that keeps a forest (B from options.txt), then one ordinary closed companion of t = 97-r-B rows through all that is left.
// Weights w >= 0 on the classes left, at most 1 on every insertion circle, bound each step: a companion row or a loop
// takes at most 1, a support wastes 5 minus the weight of its classes without the lightest (its parent).
// Companions with a four (y = 1) are NOT looked for; options.txt has a third column that says which pairs have them.
//
// usage: finish MAINS THREADS OUTDIR CHUNK [options.txt]    MAINS: lines "r:m word"; one output file per CHUNK mains,
// files already there are skipped.  LEAD lines: a finish.  OPEN lines: a search that reached its cap (CAP, default 5e6 rows).
// env DUMP=1 lists every companion search (TRY lines, for check_rings.py).
// env SETS=1 only counts the seven-support forests, without weights (for the comparison with check_sets.py).
#define main walk_main
#include "open_pairs.cpp"
#undef main
struct B12{ u64 w[12]; };
#include "ring.hpp"
static B12 S[504], Ci[840];
static u64 capn=5000000; static int setsonly=0, dump=0;
static int sh(const B12&a,const B12&b){int n=0;for(int i=0;i<12;i++)n+=__builtin_popcountll(a.w[i]&b.w[i]);return n;}
struct F{
  B12 comp[12][12]; int nc[12], ch[7], lc[4], r=0; vector<int> V; vector<float> L; unsigned optB=0; float sl[12], lw[12][720]; Comp co; string lines;
  u64 sets=0, room7=0, tried=0, rows=0, leads=0, open=0;
  bool place(int k,const B12&s){                        // component k+1 = component k and one more piece, if no cycle closes
    for(int c=0;c<nc[k];c++)if(sh(s,comp[k][c])>1)return false;
    B12 n=s; int m=0; for(int c=0;c<nc[k];c++)if(sh(s,comp[k][c]))for(int i=0;i<12;i++)n.w[i]|=comp[k][c].w[i]; else comp[k+1][m++]=comp[k][c];
    comp[k+1][m++]=n; nc[k+1]=m; return true; }
  bool room(int lv,int left,const float*w0){            // weights on what level lv leaves, for `left` rows and loops
    B12 u{}; for(int c=0;c<nc[lv];c++)for(int i=0;i<12;i++)u.w[i]|=comp[lv][c].w[i];
    float*w=lw[lv],M[840],s=0; int fr[720],nf=0; for(int c=0;c<720;c++)if(u.w[c>>6]>>(c&63)&1)w[c]=0; else{ fr[nf++]=c; w[c]=max(w0[c],0.01f); }
    float lim=float(left)+2e-3f;
    for(int it=0;it<40;it++){ for(int k=0;k<840;k++){ const uint16_t*c=circ[k]; M[k]=w[c[0]]+w[c[1]]+w[c[2]]+w[c[3]]+w[c[4]]+w[c[5]]; }
      s=0; for(int a=0;a<nf;a++){ int c=fr[a]; float m=0; for(int j=0;j<7;j++)m=max(m,M[cof[c][j]]); w[c]/=m; s+=w[c]; } if(s>lim)return false; }
    sl[lv]=lim-s; return true; }
  string what(int b){ string h; for(int i=0;i<7;i++)h+=" "+to_string(ch[i]); h+=" loops"; for(int i=0;i<b;i++)h+=" "+to_string(lc[i]); return h; }
  void loops(int at,int b){ int lv=7+b, t=97-r-b;
    if(optB>>b&1){ tried++; co.cap=300; bool ok=co.run(comp[lv],nc[lv],t,lw[lv],1); rows+=co.nodes;
      if(co.over){ float w1[720]; memcpy(w1,co.w,sizeof w1); co.cap=capn; ok=co.run(comp[lv],nc[lv],t,w1,300); rows+=co.nodes; }
      if(dump)lines+="TRY rows "+to_string(co.nodes)+what(b)+"\n";
      if(co.over){ open++; lines+="OPEN "+what(b)+"\n"; } else if(ok){ leads++; lines+="LEAD "+what(b)+" ring"; for(auto[p,l]:co.path)lines+=" "+to_string(p)+"/"+to_string(l); lines+="\n"; } }
    if(!(optB>>(b+1)))return;
    for(int k=at;k<840;k++){ float u=0; for(int l=0;l<6;l++)u+=lw[lv][circ[k][l]]; if(1-u-1e-4f>sl[lv])continue;
      if(place(lv,Ci[k])){ lc[b]=k; if(room(lv+1,t-1,lw[7]))loops(k+1,b+1); } } }
  void go(size_t at,int k,float left){
    if(k==7){ sets++; if(!setsonly&&room(7,97-r,lw[0])){ room7++; loops(0,0); } return; }
    for(size_t a=at;a+size_t(7-k)<=V.size();a++){ if(L[a]*float(7-k)>left)return; if(place(k,S[V[a]])){ ch[k]=V[a]; go(a+1,k+1,left-L[a]); } } }
};
int main(int c,char**v){
  need(c>=5,"usage: finish MAINS THREADS OUTDIR CHUNK [options.txt]"); if(getenv("CAP"))capn=strtoull(getenv("CAP"),nullptr,10); setsonly=getenv("SETS")!=nullptr; dump=getenv("DUMP")!=nullptr;
  build(); for(int s=0;s<504;s++)for(int i=0;i<12;i++)S[s].w[i]=sup[s].w[i]; for(int k=0;k<840;k++)for(int l=0;l<6;l++)Ci[k].w[circ[k][l]>>6]|=1ull<<(circ[k][l]&63);
  map<string,unsigned> OB; { ifstream f(c>5?v[5]:"options.txt"); string k,rest; unsigned b; while(f>>k>>b){ getline(f,rest); if(b>0&&b<8)OB[k]=b; } } need(!OB.empty(),"no options");
  vector<string> Ls; { ifstream f(v[1]); string s; while(getline(f,s))if(!s.empty())Ls.push_back(s); } string dir=v[3]; filesystem::create_directories(dir);
  size_t chunk=size_t(atoi(v[4])), n=(Ls.size()+chunk-1)/chunk; atomic<size_t> nx{0}; vector<thread> P; auto t0=chrono::steady_clock::now(); atomic<u64> leads{0},open{0};
  for(int k=0;k<atoi(v[2]);k++)P.emplace_back([&]{ for(;;){ size_t b=nx++; if(b>=n)break; string name=dir+"/f"+to_string(b)+".txt"; if(filesystem::exists(name))continue; string out;
    map<string,array<u64,7>> R;
    for(size_t i=b*chunk;i<min(Ls.size(),(b+1)*chunk);i++){ const string&s=Ls[i]; size_t sp=s.find(' '); string key=s.substr(0,sp), wd=s.substr(sp+1); auto it=OB.find(key); need(it!=OB.end(),"pair without options");
      auto w=make_unique<Walk>(); auto f=make_unique<F>(); int r=atoi(key.c_str()), row=0, cnt=0, p=0; B12 m{}; f->r=r; f->optB=it->second;
      for(size_t j=0;j<wd.size();){ int l=wd[j++]-'0'; need(l>=1&&l<=6,"word"); row++; for(int x=0;x<l;x++){ int cc=RC[p][x]; need(!w->vis[cc],"class repeats"); w->mark(cc); m.w[cc>>6]|=1ull<<(cc&63); cnt++; }
        w->wp[row]=p; w->wl[row]=l; int q=RQ[p][l-1], jn=0; if(j<wd.size()&&wd[j]=='['){ for(int y=1;y<5;y++)if(wd.compare(j+1,3,jname[y])==0)jn=y; need(jn>0,"join"); j+=5; } if(j<wd.size())p=j3[jn][q]; }
      need(row==r&&key==to_string(r)+":"+to_string(cnt),"word and pair differ");
      f->comp[0][0]=m; f->nc[0]=1; float w0[720]; for(float&z:w0)z=1.f/6; w->valid=0; w->space(r); float left=0; vector<pair<float,int>> z;
      if(setsonly){ for(int a=0;a<w->nv;a++)z.push_back({0.f,w->V[a]}); left=1; f->room(0,999,w0); }
      else if(f->room(0,132-r,w0)){ left=f->sl[0]; const float*W=f->lw[0]; for(int a=0;a<w->nv;a++){ int x=w->V[a]; float t=0,mn=9; for(int k2=0;k2<30;k2++){ float y=W[scl[x][k2]]; t+=y; mn=min(mn,y); } float e=max(0.f,5-(t-mn)-1e-4f); if(e<=left)z.push_back({e,x}); } }
      sort(z.begin(),z.end()); for(auto&e:z){ f->L.push_back(e.first); f->V.push_back(e.second); } if(z.size()>=7)f->go(0,0,left);
      auto&a=R[key]; u64 g[7]={1,f->sets,f->room7,f->tried,f->rows,f->leads,f->open}; for(int y=0;y<7;y++)a[size_t(y)]+=g[y]; leads+=f->leads; open+=f->open; if(!f->lines.empty())out+="MAIN "+s+"\n"+f->lines; }
    string head; for(auto&[k2,a]:R){ head+=k2; const char*nm[7]={"mains","sets","room","tried","rows","leads","open"}; for(int y=0;y<7;y++)head+=string(" ")+nm[y]+" "+to_string(a[size_t(y)]); head+="\n"; }
    save(name,head+out+"END\n"); } });
  for(auto&t:P)t.join(); printf("%zu mains, leads %llu, open %llu, %.1f s\n",Ls.size(),(unsigned long long)leads,(unsigned long long)open,chrono::duration<double>(chrono::steady_clock::now()-t0).count());
}
