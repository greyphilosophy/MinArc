// Offline attribution only. A future count must never reach a predictor.
#include <array>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <string>
#include <unordered_map>
#include <vector>

struct Forecast { unsigned short p; unsigned char lane,y; };
static_assert(sizeof(Forecast)==4);

struct Word { std::string key; double cost; };
struct Group {
    unsigned count=0, bytes=0;
    double loss=0;
    void add(const Word &w){
        ++count;
        bytes+=w.key.size();
        loss+=w.cost;
    }
    void print() const { std::printf("[%u,%u,%.8f]",count,bytes,loss); }
};

int main(){
    std::vector<Word> words;
    std::unordered_map<std::string,unsigned> freq,seen;
    std::array<Group,7> groups{};
    Word word{};
    for(unsigned i=0;i<18022496/8;i++){
        Forecast f[8];
        assert(std::fread(f,sizeof f,1,stdin)==1);
        if(f[0].lane>=10)continue;
        unsigned c=0;
        double bits=0;
        for(auto t:f){
            assert(t.lane==f[0].lane && t.y<2 && t.p<32768);
            c=2*c+t.y;
            bits-=std::log2((t.y?t.p+.5:32767.5-t.p)/32768.);
        }
        if((c|32u)-97u<26 || c>=128){
            word.key+=char(c);
            word.cost+=bits;
        }else{
            if(word.key.size()>24)groups[6].add(word);
            else if(!word.key.empty()){
                ++freq[word.key];
                words.push_back(word);
            }
            word={};
            groups[6].add({std::string(1,char(c)),bits});
        }
    }
    assert(std::getchar()==EOF);
    if(!word.key.empty())groups[6].add(word);
    for(const auto &w:words){
        unsigned n=freq[w.key];
        bool first=seen[w.key]++==0;
        unsigned j=n==1?0:n<=5?1:n<=20?2:n<=100?3:4;
        groups[j].add(w);
        if(!first && n<=5)groups[5].add(w);
    }
    std::printf("[");
    for(unsigned i=0;i<groups.size();i++){
        if(i)std::printf(",");
        groups[i].print();
    }
    std::puts("]");
}
