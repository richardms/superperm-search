// Exact build replay using the existing seven-symbol plan library.
#define SYMBOLS 7
#ifdef NDEBUG
#error These experiments require assertions
#endif
#include "../nine_symbols/joiner.hpp"
#include <cassert>
#include <fstream>
#include <iostream>
int main(int argc,char**argv) {
    assert(argc==2);
    Plan p;
    assert(p.read("--1201401004014012--04101212----2323012021423234"));
    Joining j;
    j.letters=7;
    for(int i:{0,9,14,15})j.swapped[i]=1;
    std::string open="64023640324";
    j.strings.emplace_back();
    for(char x:open)j.strings.back().push_back(x-'0');
    std::string w;std::ifstream(argv[1])>>w;
    assert(p.cost()==18);
    assert(w.size()==BASE+p.cost()+j.letters);
    assert(permutationsIn(w)==5040);
    const auto s=build(p,j);
    assert(s==w);
    std::cout<<"positive exact build "<<s.size()<<" Q "<<p.cost()<<" J "<<j.letters<<"\n";
}
