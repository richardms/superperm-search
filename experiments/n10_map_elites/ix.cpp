#include "core.h"
int main(){vector<string> r(40320);string s="01234567";do{P p;for(int k=0;k<8;k++)p[k]=s[k]-'0';r[idx(p.data())]=s;}while(next_permutation(s.begin(),s.end()));for(auto&x:r)puts(x.c_str());}
