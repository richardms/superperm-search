#include "core.h"
int main(int c,char**a){ofstream("/tmp/e0");for(int i=1;i<c;i++){init(a[i],"/tmp/e0");int rl,Q=0,n=0;for(int l=0;l<L;l++)if(at[l]>=0)Q+=K-val[l],n++;int T=stateT(&rl);build();int z=0;for(int w=0;w<W;w++)z+=wT[w]==M;printf("%s rows %d Q %d T %d rowless %d walks %d of them with %d pieces alone %d\n",a[i],n,Q,T,rl,W,M,z);}}
