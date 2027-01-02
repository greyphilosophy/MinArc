// Research codec for little-endian 16-bit repeat ranks, not arbitrary input.
#include <algorithm>
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>
using U = uint32_t;
using Bytes = std::vector<uint8_t>;
constexpr U slots = 851968, width = 512, countLimit = 356941;
constexpr U group[5][3] = {{0,1,2},{0,0,1},{0,1,0},{0,1,1},{0,0,0}};
constexpr U base[] = {0,128,1152}, bits[] = {7,10,15};

void check(bool ok) {
    if (!ok) throw std::runtime_error("invalid rank input or packet");
}
void put(Bytes &out, U n) {
    for (int i=0; i<4; ++i) out.push_back(n>>(8*i));
}
U get(const Bytes &in, size_t i) {
    U n=0;
    for (int j=3; j>=0; --j) n=n*256+in.at(i+j);
    return n;
}

struct Range {
    Bytes data;
    U lo=0, hi=~0u, code=0;
    size_t cursor=0;

    void load(const Bytes &src, size_t &pos, U n) {
        check(n>=4 && pos+n<=src.size());
        data.assign(src.begin()+pos,src.begin()+pos+n);
        pos+=n;
        for (int j=0; j<4; ++j) code=code*256+data.at(cursor++);
    }

    template<bool decode>
    U bit(U p, U target) {
        U mid=lo+((uint64_t(hi-lo)*(4096-p))>>12);
        U y=decode ? U(code>mid) : target;
        if (y) lo=mid+1;
        else hi=mid;
        while ((lo>>24)==(hi>>24)) {
            if constexpr (decode) code=code*256+data.at(cursor++);
            else data.push_back(lo>>24);
            lo<<=8;
            hi=(hi<<8)|255;
        }
        return y;
    }

    void finish() {
        for (int j=3; j>=0; --j) data.push_back(lo>>(8*j));
    }
};

// Each bank is shared by exactly one block of the chosen partition.
// Previous offsets and coder state always stay local. Process in trace order.
struct Predictor {
    std::vector<int8_t> weights, memory;
    U w, m, previous[3]={};
    static U banks(U k) { return 1+*std::max_element(group[k],group[k]+3); }
    explicit Predictor(U id) : weights(banks(id/5)*16*width),
        memory(banks(id%5)*slots), w(id/5), m(id%5) {}

    template<bool decode>
    U step(Range &coder, U tier, U rank) {
        U prev=previous[tier], prefix=1;
        auto W=weights.data()+group[w][tier]*16*width;
        auto M=memory.data()+group[m][tier]*slots;
        for (int j=int(bits[tier])-1; j>=0; --j) {
            U h=prefix*2654435761u;
            U keys[]={0,1+(prev&7),9+((h>>24)&15),
                25+((h^(prev*2246822519u))%(width-25)),25+((h>>8)%(width-25))};
            auto z=W+j*width;
            auto &recall=M[(h^(prev*3266489917u))%slots];
            int s=recall;
            for (U k:keys) s+=z[k];
            U p=2048+2040*s/(std::abs(s)+64);
            U y=coder.bit<decode>(p,((rank-base[tier])>>j)&1);
            if (y ? p<3584 : p>512) {
                int d=y ? 1 : -1;
                for (U k:keys) z[k]=std::clamp(z[k]+d,-7,7);
                recall=std::clamp(recall+d,-7,7);
            }
            prefix=prefix*2+y;
        }
        previous[tier]=prefix-(1u<<bits[tier]);
        return base[tier]+previous[tier];
    }
};

#ifndef READER
Bytes encode(const Bytes &in,U id) {
    check(in.size()%2==0 && in.size()/2<=countLimit && id<25);
    Bytes out;
    put(out,in.size()/2);
    put(out,0x31525400u+id);
    out.resize(20);
    size_t n=0;
    auto tag=[&](bool x) {
        if (n%8==0) out.push_back(0);
        out.back()|=U(x)<<(7-n%8);
        ++n;
    };
    Predictor net(id);
    Range streams[3];
    for (size_t i=0; i<in.size(); i+=2) {
        U rank=in[i]+256u*in[i+1];
        check(rank<22264);
        U tier=(rank>=128)+(rank>=1152);
        tag(tier!=0);
        if (tier) tag(tier==2);
        net.step<false>(streams[tier],tier,rank);
    }
    for (int j=0; j<3; ++j) {
        streams[j].finish();
        auto &v=streams[j].data;
        for (int k=0; k<4; ++k) out[8+4*j+k]=v.size()>>(8*k);
        out.insert(out.end(),v.begin(),v.end());
    }
    return out;
}
#else
Bytes decode(const Bytes &in) {
    U n=get(in,0), id=get(in,4)-0x31525400u;
    check(n<=countLimit && id<25);
    Bytes tags, out;
    size_t b=160;
    auto tag=[&]() {
        size_t i=b++;
        return (in.at(i/8)>>(7-i%8))&1;
    };
    for (U i=0; i<n; ++i) tags.push_back(tag()?1+tag():0);
    size_t pos=(b+7)/8;
    Range streams[3];
    for (int j=0; j<3; ++j) streams[j].load(in,pos,get(in,8+4*j));
    check(pos==in.size());
    Predictor net(id);
    for (U t:tags) {
        U rank=net.step<true>(streams[t],t,0);
        check(rank<22264);
        out.push_back(rank);
        out.push_back(rank>>8);
    }
    for (auto &s:streams) check(s.cursor==s.data.size());
    return out;
}
#endif

#ifndef TIER_NO_MAIN
int main(int argc,char **argv) try {
    check(argc>=3);
    std::ifstream f(argv[1],std::ios::binary|std::ios::ate);
    check(f && f.tellg()>=0 && f.tellg()<=4000000);
    Bytes in(static_cast<size_t>(f.tellg()));
    f.seekg(0);
    check(bool(f.read(reinterpret_cast<char*>(in.data()),in.size())));
#ifdef READER
    check(argc==3);
    auto out=decode(in);
#else
    check(argc==4);
    auto out=encode(in,std::stoul(argv[3]));
#endif
    std::ofstream g(argv[2],std::ios::binary);
    g.write(reinterpret_cast<char*>(out.data()),out.size());
    g.close();
    check(bool(g));
} catch (const std::exception &e) {
    std::cerr<<e.what()<<'\n';
    return 1;
}
#endif
