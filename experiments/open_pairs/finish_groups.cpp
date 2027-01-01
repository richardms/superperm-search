// finish_groups.cpp  -  can a main path from open_pairs be finished at 5,904?  The fast test, for mains of at most 41 rows.
//
// The same question as finish.cpp: seven complete supports that form a forest with the main, B pure loops (B from options.txt) and one
// ordinary closed companion of 97-r-B rows through all that is left.  First the main alone, as in finish.cpp.  Then the sets of seven are
// taken in groups of up to GROUP; one set of weights (groups.hpp) rules out most of a group at once.  If many sets are left when the
// weights stop getting better (more than SMALL, or fewer if they leave much room), the group is split by a support, else the companion search with these weights (priced.hpp) takes every set.
// Companions with a four (y = 1) are NOT looked for; options.txt marks the pairs that have such options with "four".
//
// usage: finish_groups MAINS THREADS OUTDIR CHUNK [options.txt [chain.txt]]   as finish.cpp; files already there are skipped.
// LEAD lines: a finish.  OPEN lines: a companion search that reached its cap (CAP, default 5e6 rows).
// env for tests: SETS=1 leaves out the test of the main alone.  NOKILL=1 rules out nothing by weights.  BOTH=1 runs the plain companion search
// (PRing) next to the fast one and stops if they differ.  ONLYB=b: only b loops.
// A file named by PCSHARE_REQUEST (tools/pcshare.py, --checkpoint) ends the run after the files in work; the same command goes on later.
// CERT=FILE writes the weights of every step for check_groups.py (one main).
#define main walk_main
#include "open_pairs.cpp"
#undef main
struct B12{ u64 w[12]; };
static B12 S[504], Ci[840];
static u64 capn=5000000; static size_t GROUP=300000, SMALL=8000; static const int ROUNDS=1200; static bool setsonly=false, both=false; static int onlyb=-1;
static int sh(const B12&a,const B12&b){int n=0;for(int i=0;i<12;i++)n+=__builtin_popcountll(a.w[i]&b.w[i]);return n;}
#include "ring.hpp"
#include <cmath>
#include "groups.hpp"
struct F{
  B12 comp[12][12]; int nc[12], ch[7], r=0; unsigned optB=0; u64 byloops[9]{}; string lines; Batch ba;
  u64 sets=0, tried=0, rows=0, solves=0, leads=0, open=0;          // sets of seven, companion searches and their rows, groups solved
  bool place(int k,const B12&s){                        // component k+1 = component k and one more piece, if no cycle closes
    for(int c=0;c<nc[k];c++)if(sh(s,comp[k][c])>1)return false;
    B12 n=s; int m=0; for(int c=0;c<nc[k];c++)if(sh(s,comp[k][c]))for(int i=0;i<12;i++)n.w[i]|=comp[k][c].w[i]; else comp[k+1][m++]=comp[k][c];
    comp[k+1][m++]=n; nc[k+1]=m; return true; }
  // the main alone: does it leave room, and which supports can still be used?
  bool room(int left,vector<int>&U){ Weights wt; uint8_t vv[720]; for(int c=0;c<720;c++)vv[c]=comp[0][0].w[c>>6]>>(c&63)&1; int used; wt.K=7; wt.run(vv,U.data(),int(U.size()),100,float(left)+.01f,used,.15f); int64_t sp=wt.spare(left); if(sp<0)return false;
    vector<int> t(U.size()); for(size_t a=0;a<U.size();a++)for(int k=0;k<30;k++)t[a]+=wt.q[scl[U[a]][k]]; if(U.size()<7)return false; vector<int> z=t; nth_element(z.begin(),z.begin()+6,z.end(),greater<int>()); int kth=z[6]; size_t y=0; for(size_t a=0;a<U.size();a++)if(kth-t[a]<=sp)U[y++]=U[a]; U.resize(y); return y>=7; }
  bool fits(int k,int s)const{ for(int c=0;c<nc[k];c++)if(sh(S[s],comp[k][c])>1)return false; return true; }
  typedef array<int16_t,7> Set;                           // supports by number; those of places k..6 are still to come
  static Set front(const Set&q,int k,int s){ Set o=q; int j=k; while(o[size_t(j)]!=s)j++; for(;j>k;j--)o[size_t(j)]=o[size_t(j-1)]; o[size_t(k)]=int16_t(s); return o; }
  // Tup of a set whose supports are placed: which components it joins, which classes it takes twice.  at: numbers of the supports in V
  Tup tuple(int k,const Set&q,const int*at){ Tup T; const int K=7-k,n0=nc[k]; T.nk=int8_t(nc[7]); auto group=[&](int c){ for(int j=0;j<nc[7];j++)if(comp[7][j].w[c>>6]>>(c&63)&1)return int8_t(j); need(false,"group"); return int8_t(0); };
    for(int j=0;j<K;j++){ T.s[j]=int8_t(at[q[size_t(k+j)]]); T.grp[j]=group(scl[q[size_t(k+j)]][0]); } B12 un{}; for(int j=0;j<n0;j++){ int c=-1; for(int i=0;i<12;i++){ if(c<0&&comp[k][j].w[i])c=i*64+__builtin_ctzll(comp[k][j].w[i]); un.w[i]|=comp[k][j].w[i]; } T.grp[K+j]=group(c); }
    B12 se{}; for(int j=0;j<K;j++)for(int i=0;i<12;i++){ u64 a=S[q[size_t(k+j)]].w[i]&~un.w[i]; for(u64 z=a&se.w[i];z;z&=z-1){ need(T.no<7,"twice"); T.ov[T.no++]=uint16_t(i*64+__builtin_ctzll(z)); } se.w[i]|=a; } return T; }
  void searches(int k,const Set&pre,const vector<int>&V,int b){ const int t=97-r-b; ba.giverooms(); if(ba.Ts.empty())return; auto&fq=ba.fq; fq.build(comp[k],nc[k],V,7-k,t); fq.begin();
    for(size_t i=0;i<ba.Ts.size();i++){ auto&T=ba.Ts[i]; tried++; byloops[b]++; bool ok=fq.run(T,b,ba.rooms[i],capn); rows+=fq.rows; if(both){ for(int j=k;j<7;j++)need(place(j,S[V[size_t(T.s[j-k])]]),"place"); bool o2=ba.pr.run(comp[7],nc[7],t,b,ba.rooms[i],capn); need(o2==ok&&ba.pr.over==fq.over,"the two companion searches differ"); }
      if(!ok&&!fq.over)continue; string s; for(int j=0;j<7;j++)s+=" "+to_string(j<k?int(pre[size_t(j)]):V[size_t(T.s[j-k])]);
      if(fq.over){ open++; lines+="OPEN"+s+" B "+to_string(b)+"\n"; } else { leads++; lines+="LEAD"+s+" loops"; for(int q:fq.lps)lines+=" "+to_string(q); lines+=" ring"; for(auto[p,l]:fq.path)lines+=" "+to_string(p)+"/"+to_string(l); lines+="\n"; } } }
  // the sets A (weights y in the solver) below a node with k supports placed: one solve; a large rest is split and goes on from the state reached
  void split(int k,vector<Set>&A,vector<float>&y,int b,const Batch::WS*from,int depth){ need(depth<400,"depth"); const u64 me=solves++; if(ba.cert){ fprintf(ba.cert,"NODE %llu %d %d",(unsigned long long)me,k,b); for(auto&q:A)for(int x:q)fprintf(ba.cert," %d",x); fputs("\n",ba.cert); } ba.Ts.clear(); vector<int> V; int at[504]; { bool in[504]{}; for(auto&q:A)for(int j=k;j<7;j++)in[q[size_t(j)]]=true; for(int s=0;s<504;s++)if(in[s]){ at[s]=int(V.size()); V.push_back(s); } } need(V.size()<128,"supports");
    for(auto&q:A){ for(int j=k;j<7;j++)need(place(j,S[q[size_t(j)]]),"place"); ba.Ts.push_back(tuple(k,q,at)); } if(from)ba.yT=y; ba.V=V; ba.KK=7-k; if(!ba.solve(comp[k],nc[k],b,97-r-b,ROUNDS,false,from))return;
    const Set pre=A[0]; if(ba.Ts.size()==1||k==7||double(ba.Ts.size())<=double(SMALL)*exp(-2*max(0.,ba.fr-.4))){ searches(k,pre,V,b); if(ba.cert)fprintf(ba.cert,"SEARCHED %zu\n",ba.Ts.size()); return; }
    A.clear(); for(auto&T:ba.Ts){ Set q=pre; for(int j=k;j<7;j++)q[size_t(j)]=int16_t(V[size_t(T.s[j-k])]); A.push_back(q); } y=ba.yT;
    auto w=make_unique<Batch::WS>(); ba.keepstate(*w); float ms[504]{}, tot=0; int nn[504]{}; for(size_t i=0;i<A.size();i++){ tot+=y[i]; for(int j=k;j<7;j++){ ms[A[i][size_t(j)]]+=y[i]; nn[A[i][size_t(j)]]++; } }
    int s=-1; float bs=-1; const float n=float(A.size()); for(int q:V)if(nn[q]&&nn[q]<int(A.size())){ float m=ms[q]/tot, f=float(nn[q])/n, v=.1f*min(m,1-m)+.9f*min(f,1-f); if(v>bs){ bs=v; s=q; } } need(s>=0,"split");
    vector<Set> A1,A2; vector<float> y1,y2; for(size_t i=0;i<A.size();i++){ bool has=false; for(int j=k;j<7;j++)has|=A[i][size_t(j)]==s; if(has){ A1.push_back(front(A[i],k,s)); y1.push_back(y[i]); } else { A2.push_back(A[i]); y2.push_back(y[i]); } } vector<Set>().swap(A);
    for(auto*q:{&y1,&y2}){ float c=0; for(float&v:*q){ v=max(v,1e-4f*tot/n); c+=v; } for(float&v:*q)v/=c; } need(place(k,S[s]),"place"); split(k+1,A1,y1,b,w.get(),depth+1); split(k,A2,y2,b,w.get(),depth+1); }
  // all sets below a node, unless they are more than cap_
  bool list(int k,const vector<int>&U,vector<Set>&o,size_t cap_){ if(k==7){ if(o.size()>=cap_)return false; Set q; for(int j=0;j<7;j++)q[size_t(j)]=int16_t(ch[j]); o.push_back(q); return true; }
    for(size_t a=0;a+size_t(7-k)<=U.size();a++){ if(!place(k,S[U[a]]))continue; ch[k]=U[a]; vector<int> N; for(size_t c=a+1;c<U.size();c++)if(fits(k+1,U[c]))N.push_back(U[c]); if(N.size()<size_t(6-k))continue; if(!list(k+1,N,o,cap_))return false; } return true; }
  void group(int k,vector<Set>&A,int b){ if(A.empty())return; for(;k<7;k++){ bool same=true; for(auto&q:A)same&=q[size_t(k)]==A[0][size_t(k)]; if(!same)break; need(place(k,S[A[0][size_t(k)]]),"place"); } sets+=A.size(); vector<float> y; split(k,A,y,b,nullptr,0); A.clear(); }
  // neighbours in the order of the walk are put together, up to GROUP sets with the same first k supports
  void go(int k,const vector<int>&U,int b){ vector<Set> buf; for(size_t a=0;a+size_t(7-k)<=U.size();a++){ if(!place(k,S[U[a]]))continue; ch[k]=U[a]; vector<int> N; for(size_t c=a+1;c<U.size();c++)if(fits(k+1,U[c]))N.push_back(U[c]); if(N.size()<size_t(6-k))continue; vector<Set> q; if(!list(k+1,N,q,GROUP)){ need(place(k,S[U[a]]),"place"); ch[k]=U[a]; go(k+1,N,b); continue; }
      if(buf.size()+q.size()>GROUP)group(k,buf,b); buf.insert(buf.end(),q.begin(),q.end()); } group(k,buf,b); }
};
#ifndef NO_MAIN
int main(int c,char**v){
  need(c>=5,"usage: finish_groups MAINS THREADS OUTDIR CHUNK [options.txt]"); if(getenv("CAP"))capn=strtoull(getenv("CAP"),nullptr,10); if(getenv("GROUP"))GROUP=strtoull(getenv("GROUP"),nullptr,10); if(getenv("SMALL"))SMALL=strtoull(getenv("SMALL"),nullptr,10); setsonly=getenv("SETS")!=nullptr; both=getenv("BOTH")!=nullptr; if(getenv("ONLYB"))onlyb=atoi(getenv("ONLYB"));
  build(); ct.build(); for(int s=0;s<504;s++)for(int i=0;i<12;i++)S[s].w[i]=sup[s].w[i]; for(int k=0;k<840;k++)for(int l=0;l<6;l++)Ci[k].w[circ[k][l]>>6]|=1ull<<(circ[k][l]&63);
  { ifstream f(c>6?v[6]:"chain.txt"); int k=0; while(k<600&&f>>hmin[k])k++; need(k>96,"no chain row"); }
  map<string,unsigned> OB; { ifstream f(c>5?v[5]:"options.txt"); string k,rest; unsigned b; while(f>>k>>b){ getline(f,rest); need(b>0&&b<512,"at most eight loops"); need(!OB.count(k),"pair twice"); OB[k]=b; } } need(!OB.empty(),"no options");
  vector<string> Ls; { ifstream f(v[1]); string s; while(getline(f,s))if(!s.empty())Ls.push_back(s); } string dir=v[3]; filesystem::create_directories(dir);
  { string z="finish_groups 3 chunk "+string(v[4]); for(int k:hmin)z+=" "+to_string(k); for(auto&[k,b]:OB)z+=" "+k+" "+to_string(b); z+=" "+to_string(capn)+" "+to_string(GROUP)+" "+to_string(SMALL)+" "+to_string(setsonly)+" "+to_string(getenv("NOKILL")!=nullptr)+" "+to_string(onlyb);
    u64 h=fnv(14695981039346656037ull,z); for(auto&l:Ls)h=fnv(h,l+"\n"); char b[64]; snprintf(b,64,"run %016llx\n",(unsigned long long)h); runline=b; }
  size_t chunk=size_t(atoi(v[4])), n=(Ls.size()+chunk-1)/chunk; atomic<size_t> nx{0}; atomic<bool> stopped{false}; vector<thread> P; auto t0=chrono::steady_clock::now(); atomic<u64> leads{0},open{0},alive{0};
  for(int k=0;k<atoi(v[2]);k++)P.emplace_back([&]{ for(;;){ if(const char*ask=getenv("PCSHARE_REQUEST"))if(filesystem::exists(ask)){ stopped=true; break; } size_t b=nx++; if(b>=n)break; string name=dir+"/f"+to_string(b)+".txt", receipt="receipt chunk "+to_string(b)+"\n"; if(done_before(name,receipt))continue; string out; map<string,array<u64,9>> BL;
    map<string,array<u64,7>> R;
    for(size_t i=b*chunk;i<min(Ls.size(),(b+1)*chunk);i++){ const string&s=Ls[i]; size_t sp=s.find(' '); string key=s.substr(0,sp), wd=s.substr(sp+1); auto it=OB.find(key); need(it!=OB.end(),"pair without options");
      auto w=make_unique<Walk>(); auto f=make_unique<F>(); int r=atoi(key.c_str()), row=0, cnt=0, p=0; B12 m{}; f->r=r; f->optB=it->second; if(getenv("CERT")){ f->ba.cert=fopen(getenv("CERT"),"w"); need(f->ba.cert&&Ls.size()==1,"CERT is for one main"); for(int a=0;a<504;a++){ fputs("SUPPORT",f->ba.cert); for(int y=0;y<30;y++)fprintf(f->ba.cert," %d",scl[a][y]); fputs("\n",f->ba.cert); } } if(onlyb>=0)f->optB&=1u<<onlyb;
      for(size_t j=0;j<wd.size();){ int l=wd[j++]-'0'; need(l>=1&&l<=6,"word"); row++; for(int x=0;x<l;x++){ int cc=RC[p][x]; need(!w->vis[cc],"class repeats"); w->mark(cc); m.w[cc>>6]|=1ull<<(cc&63); cnt++; }
        w->wp[row]=p; w->wl[row]=l; int q=RQ[p][l-1], jn=0; if(j<wd.size()&&wd[j]=='['){ for(int y=1;y<5;y++)if(wd.compare(j+1,3,jname[y])==0)jn=y; need(jn>0,"join"); j+=5; } if(j<wd.size())p=j3[jn][q]; }
      need(row==r&&key==to_string(r)+":"+to_string(cnt),"word and pair differ");
      f->comp[0][0]=m; f->nc[0]=1; w->valid=0; w->space(r); vector<int> U(w->V,w->V+w->nv);
      if(U.size()>=7&&(setsonly||(w->keep(r)&&f->room(97-r,U)))){ alive++; for(int b=0;b<9;b++)if(f->optB>>b&1)f->go(0,U,b); }
      if(f->ba.cert){ fputs("END\n",f->ba.cert); fclose(f->ba.cert); }
      auto&a=R[key]; u64 g[7]={1,f->sets,f->solves,f->tried,f->rows,f->leads,f->open}; for(int y=0;y<7;y++)a[size_t(y)]+=g[y]; leads+=f->leads; open+=f->open; auto&bl=BL[key]; for(int y=0;y<9;y++)bl[size_t(y)]+=f->byloops[y]; if(!f->lines.empty())out+="MAIN "+s+"\n"+f->lines; }
    string head; for(auto&[k2,a]:R){ head+=k2; const char*nm[7]={"mains","sets","solves","tried","rows","leads","open"}; for(int y=0;y<7;y++)head+=string(" ")+nm[y]+" "+to_string(a[size_t(y)]); head+="\n"+k2+" searches by loops"; for(int y=0;y<9;y++)head+=" "+to_string(BL[k2][size_t(y)]); head+="\n"; }
    save(name,head+out+"END\n",receipt); } });
  for(auto&t:P)t.join(); if(stopped)puts("stopped on request, finished files are kept"); printf("%zu mains, %llu with room, leads %llu, open %llu, %.1f s\n",Ls.size(),(unsigned long long)alive,(unsigned long long)leads,(unsigned long long)open,chrono::duration<double>(chrono::steady_clock::now()-t0).count());
}
#endif
