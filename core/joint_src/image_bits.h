#pragma once
#include "modes.h"
// Shared integer log-odds mixer. All state belongs to one JX01 group.
namespace image {
constexpr U patchMode=jx::patch, bmpMode=jx::firstImage, binaryMode=24, jpegMode=25, coefficientMode=27;
constexpr U progressiveMode=28, screenMode=29;
constexpr U chromaMode=31, activityMode=32, axialMode=33;
constexpr U lumaMode=34, sharedGridMode=35, paletteMode=36;
constexpr U planeMode=37, localMode=38, redMode=39, blueMode=40, lastMode=blueMode;
static_assert(lastMode==jx::lastImage);
constexpr U limit=8u<<20;
inline int magnitude(int x){return x?32-__builtin_clz(unsigned(abs(x))):0;}
inline U le(const Bytes &v,size_t pos){
    require(pos<=v.size() && v.size()-pos>=4);
    return U(v[pos])|(U(v[pos+1])<<8)|(U(v[pos+2])<<16)|(U(v[pos+3])<<24);
}
inline void put(Bytes &v,U x){
    for(int i=0;i<4;i++)v.push_back(B(x>>(8*i)));
}

// Side bytes include the exact source header and any BMP gap or trailer.
// Prefix length is charged even when compression of the header expands it.
inline Bytes join(const Bytes &side,const Bytes &stream){
    uLongf size=compressBound(side.size());
    Bytes packet(4+size);
    require(compress2(packet.data()+4,&size,side.data(),side.size(),9)==Z_OK);
    for(int i=0;i<4;i++)packet[i]=B(size>>(8*i));
    packet.resize(4+size);
    packet.insert(packet.end(),stream.begin(),stream.end());
    return packet;
}
inline Bytes split(Bytes &packet,U n){
    uLong size=le(packet,0),used=size;
    require(n<=limit && size && size<packet.size()-4);
    uLongf dest=n;Bytes side(dest);
    require(uncompress2(side.data(),&dest,packet.data()+4,&used)==Z_OK && used==size);
    side.resize(dest);packet.erase(packet.begin(),packet.begin()+4+size);
    return side;
}
struct Model {
    static constexpr int scale=4096;
    static constexpr U features=10, slots=1u<<17;
    using Key=array<U,features>;
    AC ac;
    bool reading;
    vector<array<B,2>> counts;
    int weights[512][features]{},odds[256]{},sigmoid[8193]{};
    Model(bool decode,Bytes &stream,bool single,U multiplier=2):reading(decode),counts(slots*features){
        if(decode)init(ac,move(stream));
        if(single)for(auto &w:weights)w[0]=scale;
        for(U i=0;i<256;i++){
            U x=multiplier*i+1,k=31-__builtin_clz(x);
            odds[i]=128*k+((x<<7)>>k)-128;
        }
        uint64_t v=1u<<24;
        for(int k=0;k<=4096;k++){
            int p=clamp(int(65536*v/(v+(1u<<24))),1,65535);
            sigmoid[4096+k]=p;sigmoid[4096-k]=65536-p;
            if(v<(1ULL<<42))v+=(v*5694+524288)>>20;
        }
    }
    U bit(U b,U p=32768){
        return reading?ac.code<true>(p<<14):ac.code<false>(p<<14,b);
    }
    // A fixed average and a learned mix use exactly the same observations.
    U mix(U b,U bank,const Key &key,U count,bool learn,bool fastDecay=false,bool discount=false){
        require(bank<512 && count>=1 && count<=features);
        int *w=weights[bank],x[features],sum=0;
        array<B,2> *rows[features];
        for(U j=0;j<count;j++){
            auto &v=counts[j*slots+(key[j]&(slots-1))];
            rows[j]=&v;x[j]=odds[v[1]]-odds[v[0]];
            sum+=x[j]*(learn?w[j]:scale);
        }
        int z=sum/(learn?scale:scale*int(count));
        int p=sigmoid[4096+clamp(z,-4096,4096)];
        int y=bit(b,p);
        for(U j=0;j<count;j++){
            auto &v=*rows[j];
            if(learn)w[j]=clamp(w[j]+((65536*y-p)*x[j])/(fastDecay?524288:262144),-2*scale,3*scale);
            if(v[y]==(fastDecay?31:255))for(auto &a:v)a=(a+1)/2;
            v[y]++;
            if(discount && v[1-y]>5)v[1-y]=3+v[1-y]/2;
        }
        return y;
    }
    void end(Bytes &stream){
        if(reading)ac.check_end();else stream=finish(ac);
    }
};
}
