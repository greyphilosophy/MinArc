// Exact counts without fingerprints. Sort suffix starts by their first K
// bytes, then credit each distinct prefix to its first occurrence in order.
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#include <numeric>
#include <iterator>
#include <iostream>
int main(){
    constexpr unsigned K=24;
    std::vector<unsigned char> s(std::istreambuf_iterator<char>(std::cin),{});
    if(!std::cin.eof() && std::cin.fail())return 1;
    if(s.size()>(1u<<24))return 2;
    unsigned n=s.size();
    std::vector<unsigned> idx(n);
    std::iota(idx.begin(),idx.end(),0);
    auto len=[&](unsigned i){return std::min(K,n-i);};
    std::sort(idx.begin(),idx.end(),[&](unsigned i,unsigned j){
        int c=std::memcmp(&s[i],&s[j],std::min(len(i),len(j)));
        return c?c<0:len(i)<len(j);
    });
    unsigned all[K+1]={},nonperiodic[K+1]={};
    unsigned prev=n;
    for(unsigned i:idx){
        unsigned same=0,period=4;
        while(same<std::min(len(i),len(prev)) && s[i+same]==s[prev+same])++same;
        while(period<len(i) && s[i+period]==s[i+period-4])++period;
        for(unsigned k=same+1;k<=len(i);k++){
            all[k]++;
            nonperiodic[k]+=k>period;
        }
        prev=i;
    }
    for(unsigned k=1;k<=K;k++)
        std::printf("%u %u %u\n",k,all[k],nonperiodic[k]);
}
