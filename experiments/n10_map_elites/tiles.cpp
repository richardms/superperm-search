// closed walks of rows 6 and 8 made of k copies of a unit of m rows, all loops different. usage: tiles MMAX SCORE(max (Q+3.5)/rows)
#include "core.h"
int fullsix;set<string> seen;int mm;double sc;int w[64];
void test(int m,int s){for(int r=1;r<m;r++){/* least rotation only */int c=0;for(int i=0;i<m&&!c;i++)c=w[(r+i)%m]-w[i];if(c<0)return;}
 for(int d=1;d<m;d++)if(m%d==0){bool p=true;for(int i=d;i<m&&p;i++)p=w[i]==w[i-d];if(p)return;}
 int x=0;for(int i=0;i<m;i++)x=G[x][w[i]];P g=S[x],h=g;int k=1;while(h!=S[0]){P t;for(int i=0;i<8;i++)t[i]=g[h[i]];h=t;k++;}
 if((2.0*s*k+3.5)/(m*k)>sc)return;static int mk2[L],t2=0;t2++;x=0;for(int i=0;i<m*k;i++){if(mk2[LP[x]]==t2)return;mk2[LP[x]]=t2;x=G[x][w[i%m]];}
 string u;for(int i=0;i<m;i++)u+=char('0'+w[i]);printf("%.4f %d %d %d %s\n",(2.0*s*k+3.5)/(m*k),m*k,2*s*k,k,u.c_str());}
void rec(int i,int m,int s,int smax,int run){if(i==m){if(s)test(m,s);return;}
 if(s<smax){w[i]=6;rec(i+1,m,s+1,smax,0);}if(i>0&&run<6){w[i]=8;rec(i+1,m,s,smax,run+1);}}
int main(int c,char**a){{ofstream f("/tmp/empty_tpl");}init("/dev/null","/tmp/empty_tpl");mm=atoi(a[1]);sc=atof(a[2]);int part=atoi(a[3]);for(int m=part;m<=mm;m+=4)rec(0,m,0,(int)(sc*m/2),0);}
