// Test harness for an external, digest-pinned Geo definition.
#include "geo.inc"
#include <cassert>
#include <vector>
#include <fstream>
#include <iterator>
using Byte = unsigned char;
using Bytes = std::vector<Byte>;
struct Range {
    Bytes data;
    unsigned lo=0,hi=~0u,code=0;
    size_t pos=0;
    bool read=false;
    double loss=0;
    void shift(){
        if(read)code=code*256+data.at(pos++);
        else data.push_back(lo>>24);
        lo<<=8;hi=hi*256+255;
    }
    bool bit(unsigned p,bool next){
        unsigned cut=lo+((uint64_t(hi-lo)*p)>>16);
        if(read)next=code>cut;
        loss-=std::log2((next?65536-p:p)/65536.);
        if(next)lo=cut+1;
        else hi=cut;
        while((lo>>24)==(hi>>24))shift();
        return next;
    }
};
void run(const Bytes& src,int drop,bool freeze){
    Range stream;
    Bytes header,decoded;
    size_t samples=0;
    for(int pass=0;pass<2;++pass){
        Geo geo{};
        size_t h=0;
        for(size_t off=0;off<src.size();){
            if(!Geo::sample(off)){
                if(pass)decoded.push_back(header.at(h++));
                else header.push_back(src[off]);
                ++off;continue;
            }
            unsigned raw=0;
            if(!pass)for(int j=0;j<4;j++)raw=raw*256+src.at(off+j);
            if(freeze)for(auto &f:geo.filters)f.weight=.2;
            if(drop>=0){
                geo.filters[drop].weight=0;
                double sum=0;
                for(auto &f:geo.filters)sum+=f.weight;
                for(auto &f:geo.filters)f.weight/=sum;
            }
            unsigned v=geo.process(stream,raw);
            if(pass)for(int j=3;j>=0;j--)decoded.push_back(v>>(8*j));
            else {assert(v==raw);++samples;}
            off+=4;
        }
        if(!pass){
            for(int j=0;j<4;j++)stream.shift();
            printf("%d %d %zu %zu %zu %.8f ",drop,freeze,samples,header.size(),stream.data.size(),stream.loss);
            stream.read=true;stream.lo=0;stream.hi=~0u;
            for(int j=0;j<4;j++)stream.code=stream.code*256+stream.data.at(stream.pos++);
        }else{
            assert(h==header.size()&&decoded==src&&stream.pos==stream.data.size());
            puts("exact");fflush(stdout);
        }
    }
}
int main(int argc,char**argv){
    assert(argc==2);
    std::ifstream in(argv[1],std::ios::binary);
    Bytes src(std::istreambuf_iterator<char>(in),{});
    assert(src.size()==102400);
    for(int i=-1;i<5;i++)if(i!=3)run(src,i,false);
    run(src,-1,true);
}
