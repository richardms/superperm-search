// short_companions.c  -  main paths of the mixed family at 5,904 beside one FIXED companion.
// See short_companions.md.  Compile:  cc -O2 -o short docs/n7_restrictions/short_companions.c
//
// Definitions as in README.md.  A mark is a permutation of 7 letters, a rotation class is its seven rotations.
// Inside a row abcdefg steps to acdefgb.  A join with code c1..cw drops the first w letters, appends the
// dropped letters number c1..cw and moves the last appended letter to the front.
//
// The companion is a row word walked from the mark 1234567: digits are row lengths, a bracket after a row is
// the join that leaves it (default 321), and the join after the last row must return to the first mark.
// Example: 6646664666466[4231].  "-" means no companion.
//
// Enumerated: every main reading with joins of shift three only (all five codes), from EVERY starting mark,
// whose (rows, marks) equal one of the targets R:M, with
//   (a) no rotation class visited twice;
//   (b) at most one class shared with the companion (the incidence graph of a shortest order is a tree);
//   (c) every block of k consecutive rows has at most blockmax[k] marks, where blockmax combines
//         - the report's ceilings 8n - 43k <= 5k, 25, 29, 33, 36, 40, 43            (always),
//         - the published chain row: holes >= hmin[k]                                (if a table file is given),
//         - the report's score bounds for orders with positive total excess:
//           3n - 16k <= 20, <= 14 for 46..95 rows, <= 13 for 70..88 rows             (only with FIXMAIN_U=1);
//   (d) optional forest test on every prefix (KP > 0): there are KP complete supports, each meeting the prefix
//       at most once and the companion at most once, that form a forest together with the prefix and the
//       companion.  A found set is remembered and re-used; a search that exceeds FCAP steps counts as passed.
//       The runs of short_companions.md use KP = 0 and test the complete mains afterwards in Python.
//   (e) optional direction rule (FIXMAIN_HALF=1), ONLY for a companion whose reversed class set is a
//       relabelling of a class set that is searched as well (short_companions.py checks this): reading a main
//       backwards gives a main beside the reversed companion with the row lengths in reverse order, so it is
//       enough to list the mains whose first floor(R/2) rows hold at least as many marks as their last
//       floor(R/2) rows.
//   (f) optional start marks by orbit (FIXMAIN_RELABEL=s1[,s2...]): each s is a relabelling, written as the
//       images of 1..7, that maps the class set of the companion onto itself (the program checks this).  The
//       image of a main beside the companion is then again a main beside it, with the same rows and joins, so
//       only the start marks that are the first of their orbit are searched.  List every such relabelling
//       except the identity.  The listed mains are then one per orbit, not all of them.
// Output: one line per complete main that passes (a) to (e), then the number of prefixes per row.
//
// Without the forest test (KP = 0, the setting of every run of short_companions.md) the tree is walked by `recf`,
// which visits the same prefixes in the same order as the plain `rec` and prints the same lines, in about
// 0.4 of the time.  FIXMAIN_PLAIN=1 walks it with `rec` instead: tests/test_short_companions_fast.py compares
// the two outputs byte for byte.
//
// usage: short COMPANION "R:M[,R:M...]" [parts=1] [part=0] [hminfile|-] [KP=7] [nodecap=0]
//        parts > 0: the start marks with index = part (mod parts), marks in lexicographic order;
//        parts = -1: only the start mark number `part` (0 = 1234567).
// env:   FIXMAIN_U=1, FIXMAIN_HALF=1, FIXMAIN_RELABEL=s1[,s2...], FIXMAIN_SAMPLE=D,mod (below row D expand
//        one prefix in mod; size estimates only), FIXMAIN_FCAP=steps (default 200000), FIXMAIN_FDEPTH=d
//        (forest test from row d on), FIXMAIN_PLAIN=1 (with KP = 0: the plain walk, for comparison)
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#define NP 5040
#define MAXR 128
#define MAXN 800
static int perm[NP][7]; static int idx7[823543];
static int cls[NP], rs[NP], rep[720];
static int j3[5][NP]; static char j3name[5][4];
static int j4[23][NP]; static char j4name[23][5];
static int nsup=0, supcls[504][30], nsc[504], clssup[720][21], ncs[720];
typedef struct{uint64_t w[12];} bs;
static bs SUPB[504];
static int enc(const int*a){int v=0;for(int i=0;i<7;i++)v=v*7+a[i];return v;}
static void build(void){
  int n=0;
  for(int v=0;v<823543;v++){int x=v,d[7],ok=1,seen=0;for(int i=6;i>=0;i--){d[i]=x%7;x/=7;}
    for(int i=0;i<7;i++){if(seen>>d[i]&1){ok=0;break;}seen|=1<<d[i];}
    if(ok){memcpy(perm[n],d,sizeof d);idx7[v]=n;n++;}else idx7[v]=-1;}
  if(n!=NP){fprintf(stderr,"bad perm table\n");exit(1);}
  static int cmap[823543]; memset(cmap,-1,sizeof cmap); int nc=0;
  for(int p=0;p<NP;p++){int r[7];int z=0;for(int i=0;i<7;i++)if(perm[p][i]==0)z=i;
    for(int i=0;i<7;i++)r[i]=perm[p][(z+i)%7];
    int e=enc(r); if(cmap[e]<0){rep[nc]=idx7[e];cmap[e]=nc++;} cls[p]=cmap[e];}
  if(nc!=720){fprintf(stderr,"bad class table\n");exit(1);}
  for(int p=0;p<NP;p++){int*q=perm[p];int r[7]={q[0],q[2],q[3],q[4],q[5],q[6],q[1]};rs[p]=idx7[enc(r)];}
  int c3[6][3]={{0,1,2},{0,2,1},{1,0,2},{1,2,0},{2,0,1},{2,1,0}}; int k=0;
  for(int c=5;c>=1;c--){
    for(int p=0;p<NP;p++){int*q=perm[p];int t[7];for(int i=0;i<4;i++)t[i]=q[3+i];for(int i=0;i<3;i++)t[4+i]=q[c3[c][i]];
      int r[7];r[0]=t[6];for(int i=0;i<6;i++)r[1+i]=t[i]; j3[k][p]=idx7[enc(r)];}
    sprintf(j3name[k],"%d%d%d",c3[c][0]+1,c3[c][1]+1,c3[c][2]+1);k++;}
  k=0;
  for(int i0=0;i0<4;i0++)for(int i1=0;i1<4;i1++)for(int i2=0;i2<4;i2++)for(int i3=0;i3<4;i3++){
    if(i0==i1||i0==i2||i0==i3||i1==i2||i1==i3||i2==i3)continue;
    if(i0==0&&i1==1&&i2==2&&i3==3)continue;
    int c4[4]={i0,i1,i2,i3};
    for(int p=0;p<NP;p++){int*q=perm[p];int t[7];for(int i=0;i<3;i++)t[i]=q[4+i];for(int i=0;i<4;i++)t[3+i]=q[c4[i]];
      int r[7];r[0]=t[6];for(int i=0;i<6;i++)r[1+i]=t[i]; j4[k][p]=idx7[enc(r)];}
    sprintf(j4name[k],"%d%d%d%d",i0+1,i1+1,i2+1,i3+1);k++;}
  // complete supports: the 30 classes inducing a given circular order on five fixed letters
  static int smap[16807]; memset(smap,-1,sizeof smap);
  for(int c=0;c<720;c++){ int p=rep[c];
    for(int y=0;y<7;y++)for(int z=y+1;z<7;z++){ int rest[5],m=0; for(int i=0;i<7;i++){int v=perm[p][i]; if(v!=y&&v!=z)rest[m++]=v;}
      int mi=0; for(int i=1;i<5;i++)if(rest[i]<rest[mi])mi=i; int e=0; for(int i=0;i<5;i++)e=e*7+rest[(mi+i)%5];
      if(smap[e]<0){smap[e]=nsup++;} int s=smap[e]; supcls[s][nsc[s]++]=c; clssup[c][ncs[c]++]=s; SUPB[s].w[c>>6]|=1ULL<<(c&63); } }
  if(nsup!=504){fprintf(stderr,"bad support table\n");exit(1);}
  for(int s=0;s<504;s++) if(nsc[s]!=30){fprintf(stderr,"bad support size\n");exit(1);}
  for(int c=0;c<720;c++) if(ncs[c]!=21){fprintf(stderr,"bad class degree\n");exit(1);}
}
static void pname(int p,char*o){for(int i=0;i<7;i++)o[i]='1'+perm[p][i];o[7]=0;}
static inline int pc12(const bs*a,const bs*b){int n=0;for(int i=0;i<12;i++)n+=__builtin_popcountll(a->w[i]&b->w[i]);return n;}

static unsigned char inK[720]; static int nK=0; static bs Kb;
static void walk_companion(const char*w){
  int p=idx7[enc((int[]){0,1,2,3,4,5,6})], start=p, rows=0, marks=0, fours=0; const char*s=w;
  while(*s){
    if(*s<'1'||*s>'6'){fprintf(stderr,"bad companion word at '%s'\n",s);exit(1);}
    int l=*s-'0'; s++; int q=p;
    for(int i=0;i<l;i++){ int c=cls[q]; if(inK[c]){fprintf(stderr,"companion repeats a class\n");exit(1);} inK[c]=1; Kb.w[c>>6]|=1ULL<<(c&63); nK++; marks++; if(i<l-1)q=rs[q]; }
    rows++;
    char code[8]="321";
    if(*s=='['){ const char*e=strchr(s,']'); if(!e||e-s-1>4||e-s-1<3){fprintf(stderr,"bad join\n");exit(1);} memcpy(code,s+1,e-s-1); code[e-s-1]=0; s=e+1; }
    int nx=-1;
    if(strlen(code)==3){ for(int k=0;k<5;k++) if(!strcmp(code,j3name[k])) nx=j3[k][q]; }
    else { for(int k=0;k<23;k++) if(!strcmp(code,j4name[k])) nx=j4[k][q]; fours++; }
    if(nx<0){fprintf(stderr,"unknown join code %s\n",code);exit(1);}
    p=nx;
  }
  if(p!=start){fprintf(stderr,"companion does not close\n");exit(1);}
  printf("companion %s: rows %d marks %d holes %d fours %d classes %d, closes on its first mark\n",w,rows,marks,6*rows-marks,fours,nK);
}

// ---- targets and envelope tables
static int nt=0, TR[32], TM[32], Rmax=0;
static int blockmax[MAXR+1];
static unsigned OKT[MAXR+1][MAXN], ENDT[MAXR+1][MAXN], MORET[MAXR+1][MAXN];
static int hmin[512], usehmin=0, useU=0, useHalf=0, HA[32], HN[32], fdepth=0;
static void make_tables(void){
  for(int t=0;t<nt;t++){ HA[t]=TR[t]/2; int mid=TR[t]-2*HA[t]; HN[t]=(TM[t]-6*mid+1)/2; }   // 2*first + 6*mid >= M
  for(int k=0;k<=MAXR;k++){
    int ce= k<6?5*k: k<9?25: k<13?29: k<20?33: k<24?36: k<31?40:43;
    int b=(ce+43*k)/8; if(b>6*k) b=6*k;                       // 8n - 43k <= ce
    if(usehmin && 6*k-hmin[k]<b) b=6*k-hmin[k];
    if(useU){ int h=20; if(k>=46&&k<=95) h=14; if(k>=70&&k<=88) h=13; int u=(h+16*k)/3; if(u<b) b=u; }
    blockmax[k]=b;
  }
  for(int i=0;i<=Rmax;i++) for(int n=0;n<MAXN;n++) for(int t=0;t<nt;t++){
    if(i>TR[t]) continue; int rem=TR[t]-i, need=TM[t]-n;
    if(need<rem || need>blockmax[rem]) continue;
    if(useHalf && i<=HA[t] && n<HN[t]-blockmax[HA[t]-i]) continue;      // the first half must still be able to hold its share
    OKT[i][n]|=1u<<t; if(rem==0) ENDT[i][n]|=1u<<t; else MORET[i][n]|=1u<<t;
  }
}

// ---- dynamic state
static unsigned char vis[720]; static bs visb; static int supK[504], scnt[504];
static int KP=7; static int wit[8]; static int haveW=0; static unsigned char inW[504]; static int dirty=1;
static long long fcap=200000, fsteps, n_verify, n_search, n_search_fail, n_capped;
static inline void addc(int c){
  vis[c]=1; visb.w[c>>6]|=1ULL<<(c&63);
  if(!KP) return;
  const int*L=clssup[c]; for(int t=0;t<21;t++){ int s=L[t]; scnt[s]++; if(inW[s]) dirty=1; }
}
static inline void delc(int c){
  vis[c]=0; visb.w[c>>6]&=~(1ULL<<(c&63));
  if(!KP) return;
  const int*L=clssup[c]; for(int t=0;t<21;t++) scnt[L[t]]--;
}
// components of the forest as class sets; adding a support that has two classes in one component closes a cycle
static inline int attach(bs*comp,int*nc,const bs*S){
  bs m=*S; int keep=0;
  for(int a=0;a<*nc;a++){ int n=pc12(&comp[a],S); if(n>1) return 0; if(n){ for(int i=0;i<12;i++) m.w[i]|=comp[a].w[i]; } else comp[keep++]=comp[a]; }
  comp[keep++]=m; *nc=keep; return 1;
}
static int base_comps(bs*comp,int hits){ if(nK==0){ comp[0]=visb; return 1; }
  if(hits){ for(int i=0;i<12;i++) comp[0].w[i]=visb.w[i]|Kb.w[i]; return 1; } comp[0]=visb; comp[1]=Kb; return 2; }
static int verify_wit(int hits){
  n_verify++;
  for(int a=0;a<KP;a++) if(scnt[wit[a]]>1) return 0;
  bs comp[12]; int nc=base_comps(comp,hits);
  for(int a=0;a<KP;a++) if(!attach(comp,&nc,&SUPB[wit[a]])) return 0;
  return 1;
}
static int cand[504], ncand, chosen[8];
static int search_rec(int k,int start,const bs*comp,int nc){
  if(k==KP) return 1;
  if(++fsteps>fcap) return -1;
  for(int a=start;a<ncand;a++){
    if(ncand-a<KP-k) return 0;
    bs c2[12]; memcpy(c2,comp,nc*sizeof(bs)); int n2=nc;
    if(!attach(c2,&n2,&SUPB[cand[a]])) continue;
    chosen[k]=cand[a];
    int r=search_rec(k+1,a+1,c2,n2); if(r) return r;
  }
  return 0;
}
static int forest_ok(int hits){          // 1 = a forest of KP eligible supports exists (or unknown), 0 = none exists
  if(KP==0) return 1;
  if(haveW && !dirty) return 1;
  if(haveW && verify_wit(hits)){ dirty=0; return 1; }
  n_search++;
  ncand=0;
  if(haveW) for(int a=0;a<KP;a++){ int s=wit[a]; if(scnt[s]<=1) cand[ncand++]=s; }     // old members first
  for(int s=0;s<504;s++) if(supK[s]<=1 && scnt[s]<=1 && !(haveW&&inW[s])) cand[ncand++]=s;
  if(ncand<KP){ n_search_fail++; return 0; }
  bs comp[12]; int nc=base_comps(comp,hits); fsteps=0;
  int r=search_rec(0,0,comp,nc);
  if(r==0){ n_search_fail++; return 0; }
  if(haveW) for(int a=0;a<KP;a++) inW[wit[a]]=0;
  if(r<0){ n_capped++; haveW=0; dirty=1; return 1; }
  for(int a=0;a<KP;a++){ wit[a]=chosen[a]; inW[wit[a]]=1; } haveW=1; dirty=0; return 1;
}

static long long nodes[MAXR+1], total, capn, found, foundt[32];
static int NM[MAXR+1], wl[MAXR+1], wj[MAXR+1], startmark, maxdepth=0;
static int sampD=-1; static long long sampmod=1, sampctr=0, sampkept=0;
static void emit(int i2,unsigned tm,int hits){
  for(int t=0;t<nt;t++) if(tm>>t&1){ found++; foundt[t]++;
    char nm[8]; pname(startmark,nm); int alive=0; for(int s=0;s<504;s++) if(supK[s]<=1&&pc12(&SUPB[s],&visb)<=1) alive++;
    printf("MAIN target=%d:%d start=%s shared=%d alive=%d word=",TR[t],TM[t],nm,hits,alive);
    for(int i=0;i<i2;i++){ printf("%d",wl[i]); if(i<i2-1&&wj[i]!=0) printf("[%s]",j3name[wj[i]]); } printf("\n"); fflush(stdout); }
}
static void rec(int p,int i,int n,int hits,unsigned tmask){
  int i2=i+1, nmax=MAXN;
  for(int j=0;j<=i;j++){ int v=NM[j]+blockmax[i2-j]; if(v<nmax) nmax=v; }
  int lmax=nmax-n; if(lmax>6) lmax=6;
  int q=p, hh=hits, added[6], na=0;
  for(int l=1;l<=lmax;l++){
    int c=cls[q];
    if(vis[c]) break;
    if(inK[c]){ if(hh>=1) break; hh++; dirty=1; }
    addc(c); added[na++]=c;
    int n2=n+l;
    unsigned tm=tmask&OKT[i2][n2];
    if(tm && useHalf) for(int t=0;t<nt;t++) if((tm>>t&1) && i2==TR[t]-HA[t]){ int first= HA[t]==i2 ? n2 : NM[HA[t]]; if(first+n2<TM[t]) tm&=~(1u<<t); }
    if(tm){
      if(i2>=fdepth && !forest_ok(hh)) break;         // no forest now, so none for any extension
      nodes[i2]++; total++; if(i2>maxdepth) maxdepth=i2;
      if(capn&&total>capn){ printf("NODE CAP\n"); for(int d=1;d<=Rmax;d++) if(nodes[d]) printf("depth %d: %lld\n",d,nodes[d]); exit(2); }
      wl[i]=l;
      if(ENDT[i2][n2]&tm) emit(i2,ENDT[i2][n2]&tm,hh);
      if(MORET[i2][n2]&tm){
        int go=1;
        if(i2==sampD){ uint64_t h=(uint64_t)(sampctr++)*0x9E3779B97F4A7C15ULL; if((h>>20)%sampmod!=0) go=0; else sampkept++; }
        if(go){ NM[i2]=n2;
          for(int k=0;k<5;k++){ int nx=j3[k][q]; if(vis[cls[nx]]) continue; wj[i]=k; int d0=dirty; rec(nx,i2,n2,hh,tm&MORET[i2][n2]); dirty=d0; } }
      }
    }
    q=rs[q];
  }
  while(na) delc(added[--na]);
}
// ---- the same walk without the forest test (KP = 0): the same prefixes in the same order, with less work per prefix.
// What differs from rec:
//   - the classes along a row and the five rows that can follow a last mark are read from tables;
//   - before a row is entered, the number of free classes at its head is taken without a branch, and the row is
//     entered only if that allows a length that leaves some live target within reach (rec enters it, walks it and
//     finds no prefix; nothing is counted or printed in between);
//   - the classes of a row are marked only when a prefix needs them;
//   - the block bounds (c) are taken once per prefix, for the next row, instead of once per row entered.
typedef struct{ uint16_t rc[6], rq[6]; uint8_t kfirst, pad[7]; } rowrec;        // the row from a start mark: its classes, its marks, the place of its first companion class (6 = none)
typedef struct{ uint16_t nx[5]; uint8_t kb[5][2]; uint16_t rc[5][6]; } joinrec; // after a last mark: the five next start marks, the classes of their rows, and the places
static rowrec ROW[NP]; static joinrec JROW[NP];                                 //   the companion closes while the main has not met it [0] / has met it [1]
static unsigned char*L6; static int l6all=0;                                    // bit l of L6ROW(mask,i)[n]: after n marks in i-1 rows, a row of l marks leaves a target of the mask
#define L6ROW(mask,i) (L6+((size_t)(l6all?0:(mask))*(Rmax+2)+(i))*MAXN)
static unsigned EM[MAXR+2], MM[MAXR+2], HALFT[MAXR+2];                          // the targets that end at row i, that go on after it, that the direction rule tests at it
#define BIG16 20000
static int16_t NM16[MAXR+48], PB16[2*MAXR+96];                                  // NM as 16-bit numbers; PB16[MAXR+32-k] = blockmax[k] for 1 <= k <= MAXR, large elsewhere
static unsigned kmask_of(int p){ unsigned m=0; int q=p; for(int l=0;l<6;l++){ if(inK[cls[q]]) m|=1u<<l; q=rs[q]; } return m; }
static void make_fast_tables(void){
  for(int p=0;p<NP;p++){ int q=p; for(int l=0;l<6;l++){ ROW[p].rc[l]=cls[q]; ROW[p].rq[l]=q; q=rs[q]; }
    unsigned km=kmask_of(p); ROW[p].kfirst= km ? __builtin_ctz(km) : 6; }
  for(int p=0;p<NP;p++) for(int k=0;k<5;k++){ int nx=j3[k][p]; unsigned km=kmask_of(nx);
    JROW[p].nx[k]=nx; for(int l=0;l<6;l++) JROW[p].rc[k][l]=ROW[nx].rc[l];
    JROW[p].kb[k][0]=km&(km-1);                         // one companion class may be met: its second and later classes in the row are closed
    JROW[p].kb[k][1]=km; }                              // it has been met: all its classes are closed
  for(int i=0;i<=MAXR+1;i++) for(int t=0;t<nt;t++){ if(TR[t]==i) EM[i]|=1u<<t; if(TR[t]>i) MM[i]|=1u<<t; if(TR[t]-HA[t]==i) HALFT[i]|=1u<<t; }
  l6all= nt>6; unsigned nm= l6all ? 1 : 1u<<nt;         // with more than six targets one table for "any target": rows are then entered a little more often
  L6=calloc((size_t)nm*(Rmax+2)*MAXN,1); if(!L6){fprintf(stderr,"no memory\n");exit(1);}
  for(unsigned m=0;m<nm;m++){ unsigned mm= l6all ? ~0u : m; unsigned char*a=L6ROW(m,0);
    for(int i=0;i<=Rmax;i++) for(int n=0;n+6<MAXN;n++) for(int l=1;l<=6;l++) if(OKT[i][n+l]&mm) a[(size_t)i*MAXN+n]|=1u<<l; }
  for(int x=0;x<2*MAXR+96;x++){ int k=MAXR+32-x, b= (k>=1&&k<=MAXR) ? blockmax[k] : BIG16; PB16[x]= b<-BIG16 ? -BIG16 : b; }
}
static inline int room16(int i2,int n){                 // the most marks that the block bounds leave to row number i2 after NM[0..i2-1], at most 6:
  const int16_t*B=PB16+(MAXR+32-i2); int16_t m=BIG16; int e=(i2+15)&~15;        //   min over j < i2 of NM[j] + blockmax[i2-j], less n, as at the head of rec
  for(int j=0;j<e;j++){ int16_t v=(int16_t)(NM16[j]+B[j]); if(v<m) m=v; }       //   (B[j] is large for j >= i2, so whole blocks of 16 can be taken)
  int lmax=m-n; return lmax>6?6:lmax;
}
static void recf(int p,int i,int n,int hits,unsigned tmask,unsigned lmask){     // lmask: the lengths to try, all of them within the free classes of the row
  const int i2=i+1; const rowrec*R=&ROW[p]; const unsigned*okt=OKT[i2]+n; int marked=0;
  do{
    int l=__builtin_ctz(lmask); lmask&=lmask-1;
    unsigned tm=tmask&okt[l]; if(!tm) continue;
    int n2=n+l;
    if(useHalf && (tm&HALFT[i2])){ for(int t=0;t<nt;t++) if((tm>>t&1) && i2==TR[t]-HA[t]){ int first= HA[t]==i2 ? n2 : NM[HA[t]]; if(first+n2<TM[t]) tm&=~(1u<<t); }
      if(!tm) continue; }
    while(marked<l) vis[R->rc[marked++]]=1;
    int hh=hits|(R->kfirst<l);                          // a row with free classes holds a companion class only if the main has not met the companion
    nodes[i2]++; total++; if(i2>maxdepth) maxdepth=i2;
    if(capn&&total>capn){ printf("NODE CAP\n"); for(int d=1;d<=Rmax;d++) if(nodes[d]) printf("depth %d: %lld\n",d,nodes[d]); exit(2); }
    wl[i]=l;
    if(tm&EM[i2]){ memset(&visb,0,sizeof visb); for(int c=0;c<720;c++) if(vis[c]) visb.w[c>>6]|=1ULL<<(c&63); emit(i2,tm&EM[i2],hh); }
    unsigned tmo=tm&MM[i2];
    if(tmo){
      int go=1;
      if(i2==sampD){ uint64_t h=(uint64_t)(sampctr++)*0x9E3779B97F4A7C15ULL; if((h>>20)%sampmod!=0) go=0; else sampkept++; }
      if(go){ NM[i2]=n2; NM16[i2]=(int16_t)n2;
        int lm=room16(i2+1,n2);
        if(lm>=1){ unsigned allowed=L6ROW(tmo,i2+1)[n2]&((2u<<lm)-1);
          if(allowed){ const joinrec*J=&JROW[R->rq[l-1]];
            for(int k=0;k<5;k++){ const uint16_t*r=J->rc[k];
              unsigned v=vis[r[0]]|vis[r[1]]<<1|vis[r[2]]<<2|vis[r[3]]<<3|vis[r[4]]<<4|vis[r[5]]<<5;
              unsigned f=__builtin_ctz(v|J->kb[k][hh]|64u);                     // free classes at the head of the row
              unsigned lmk=allowed&((2u<<f)-1);
              if(lmk){ wj[i]=k; recf(J->nx[k],i2,n2,hh,tmo,lmk); } } } }
      }
    }
  }while(lmask);
  while(marked) vis[R->rc[--marked]]=0;
}
static void start_fast(int p){
  int lm=room16(1,0); if(lm<1) return;
  unsigned km=kmask_of(p), f=__builtin_ctz((km&(km-1))|64u), lmk=L6ROW((1u<<nt)-1,1)[0]&((2u<<lm)-1)&((2u<<f)-1);
  if(lmk) recf(p,0,0,0,(1u<<nt)-1,lmk);
}
static int nrel=0, relp[8][7];
static int relabelled(int k,int p){ int q[7]; for(int i=0;i<7;i++) q[i]=relp[k][perm[p][i]]; return idx7[enc(q)]; }
static int first_in_orbit(int p){ for(int k=0;k<nrel;k++) if(relabelled(k,p)<p) return 0; return 1; }
int main(int argc,char**argv){
  if(argc<3){fprintf(stderr,"usage: short COMPANION R:M[,R:M...] [parts] [part] [hminfile|-] [KP] [nodecap]\n");return 1;}
  build();
  if(strcmp(argv[1],"-")) walk_companion(argv[1]); else printf("no companion\n");
  { char buf[400]; strncpy(buf,argv[2],399); buf[399]=0; for(char*tk=strtok(buf,",");tk;tk=strtok(NULL,",")){ if(sscanf(tk,"%d:%d",&TR[nt],&TM[nt])!=2||nt>=31){fprintf(stderr,"bad target\n");return 1;} if(TR[nt]>Rmax)Rmax=TR[nt]; if(TR[nt]>MAXR||TM[nt]>MAXN-8){fprintf(stderr,"target too large\n");return 1;} nt++; } }
  int parts=argc>3?atoi(argv[3]):1, part=argc>4?atoi(argv[4]):0;
  if(argc>5&&strcmp(argv[5],"-")){ FILE*f=fopen(argv[5],"r"); if(!f){fprintf(stderr,"no table file\n");return 1;} int k=0; while(k<512&&fscanf(f,"%d",&hmin[k])==1)k++; fclose(f); for(;k<512;k++)hmin[k]=100000; usehmin=1; }
  if(argc>6) KP=atoi(argv[6]); if(KP>8){fprintf(stderr,"KP too large\n");return 1;}
  capn=argc>7?atoll(argv[7]):0;
  if(getenv("FIXMAIN_U")) useU=1;
  if(getenv("FIXMAIN_FCAP")) fcap=atoll(getenv("FIXMAIN_FCAP"));
  if(getenv("FIXMAIN_HALF")) useHalf=1;
  if(getenv("FIXMAIN_FDEPTH")) fdepth=atoi(getenv("FIXMAIN_FDEPTH"));
  if(getenv("FIXMAIN_SAMPLE")){ sscanf(getenv("FIXMAIN_SAMPLE"),"%d,%lld",&sampD,&sampmod); printf("SAMPLING: below row %d only one prefix in %lld is expanded\n",sampD,sampmod); }
  make_tables();
  int fast= KP==0 && !getenv("FIXMAIN_PLAIN"); if(fast) make_fast_tables();
  if(getenv("FIXMAIN_RELABEL")){ char buf[200]; strncpy(buf,getenv("FIXMAIN_RELABEL"),199); buf[199]=0;
    for(char*tk=strtok(buf,",");tk;tk=strtok(NULL,",")){
      if(nrel>=8||strlen(tk)!=7){fprintf(stderr,"bad relabelling\n");return 1;}
      int seen=0; for(int i=0;i<7;i++){ int v=tk[i]-'1'; if(v<0||v>6||(seen>>v&1)){fprintf(stderr,"bad relabelling\n");return 1;} seen|=1<<v; relp[nrel][i]=v; }
      for(int p=0;p<NP;p++) if(inK[cls[p]]&&!inK[cls[relabelled(nrel,p)]]){fprintf(stderr,"relabelling %s does not map the companion onto itself\n",tk);return 1;}
      nrel++; }
    printf("start marks: only the first of each orbit under %d relabelling(s) of the companion onto itself\n",nrel); }
  for(int s=0;s<504;s++){ supK[s]=0; for(int u=0;u<30;u++) supK[s]+=inK[supcls[s][u]]; }
  { int e=0; for(int s=0;s<504;s++) if(supK[s]<=1) e++; printf("complete supports meeting the companion at most once: %d\n",e); }
  printf("targets:"); for(int t=0;t<nt;t++) printf(" %d rows %d marks (holes %d, 3m-16r = %d)",TR[t],TM[t],6*TR[t]-TM[t],3*TM[t]-16*TR[t]);
  printf("\nbounds: report ceilings%s%s%s; forest test with %d complete supports%s from row %d; starts part %d of %d\n",usehmin?" + published chain row":"",useU?" + report score bounds for positive excess":"",useHalf?" + first half holds at least as many marks as the last half":"",KP,KP?"":" (off)",fdepth,part,parts);
  NM[0]=0; long long starts=0;
  if(parts<0){ startmark=part; dirty=1; if(fast) start_fast(part); else rec(part,0,0,0,(1u<<nt)-1); starts=1; }
  else for(int p=0;p<NP;p++){ if(p%parts!=part) continue; if(!first_in_orbit(p)) continue; startmark=p; starts++; dirty=1; long long b=total,f=found; if(fast) start_fast(p); else rec(p,0,0,0,(1u<<nt)-1);
    if(getenv("FIXMAIN_LOG")){ char nm[8]; pname(p,nm); fprintf(stderr,"start %d %s inK %d prefixes %lld mains %lld\n",p,nm,inK[cls[p]],total-b,found-f); } }
  printf("starts %lld, prefixes %lld, deepest row reached %d, complete mains %lld (per target:",starts,total,maxdepth,found);
  for(int t=0;t<nt;t++) printf(" %lld",foundt[t]); printf(")\n");
  printf("forest test: verifications %lld, searches %lld, searches with no forest %lld, searches over the cap %lld\n",n_verify,n_search,n_search_fail,n_capped);
  printf("prefixes by rows:"); for(int d=1;d<=Rmax;d++) printf(" %lld",nodes[d]); printf("\n");
  if(sampD>0){ double tot=0; for(int d=1;d<=Rmax;d++) tot+= d<=sampD ? (double)nodes[d] : (double)nodes[d]*sampctr/(sampkept?sampkept:1);
    printf("sampled %lld of %lld prefixes at row %d; estimated prefixes for these starts %.4g; estimated complete mains %.4g\n",sampkept,sampctr,sampD,tot,(double)found*sampctr/(sampkept?sampkept:1)); }
  return 0;
}
