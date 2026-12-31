#include <cstdio>
#include <vector>
#include <string>
#include <iostream>
#include <fstream>
using namespace std;int main(int c,char**a){ifstream f(a[1]);string w;f>>w;int n=10;vector<bool> s(10000000000ull/1,false);long d=0;unsigned long long m=1000000000ull;unsigned long long v=0;for(size_t i=0;i<w.size();i++){if(w[i]<'0'||w[i]>'9'){puts("bad letter");return 1;}v=(v%m)*10+(w[i]-48);if(i+1>=n){int mk=0;for(int k=0;k<n;k++)mk|=1<<(w[i-k]-48);if(mk==1023&&!s[v]){s[v]=true;d++;}}}printf("letters %zu different permutations %ld of 3628800 %s\n",w.size(),d,d==3628800?"ALL":"MISSING");}
