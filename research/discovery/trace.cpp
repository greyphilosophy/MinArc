#include "../../core/codec.h"
#include "../../core/online_model.h"
#include "feedback.h"

// One 32-bit word holds the probability and actual bit.
struct Trace {
    vector<U> words;
    template<bool decode> U code(U p, U bit) {
        words.push_back((p>>14)*2+bit);
        return bit;
    }
};

template<int mode> void encode(const vector<U>& trace, U first, U after) {
    Calibration cal{};
    AC coder;
    double price[3]={};
    for (U i=0;i<trace.size();++i) {
        U q=trace[i]>>1, bit=trace[i]&1;
        if constexpr (mode==0) {
            U probBit=bit?q:65536-q;
            price[(i>=first)+(i>=after)] += 16-log2(double(probBit));
            coder.code<false>(q<<14,bit);
        } else if (cal.step<mode,false>(coder,q,bit)!=bit) abort();
    }
    coder.finish();
    cout<<setprecision(16)<<price[0]/8<<" "<<price[1]/8<<" "<<price[2]/8<<"\n";
    ofstream out("payload",ios::binary);
    out.write((char*)coder.b.v.data(),coder.b.v.size());
    if (!out) exit(3);
}

int main(int argc,char**argv) {
    if (argc!=5) return 2;
    int mode=stoi(argv[1]);
    ifstream in(argv[2],ios::binary|ios::ate);
    if (!in || in.tellg()<=0) return 2;
    size_t size=in.tellg();
    in.seekg(0);
    Trace t;
    if (mode<0) {
        if(size>67108864) return 2;
        vector<B> data(size+pad);
        if(!in.read((char*)data.data()+pad,size)) return 2;
        vector<Cell> cells(1<<25);
        vector<U> last(1<<21);
        tables();
        t.words.reserve(size*8);
        online_model<false>(data,t,cells,last);
        ofstream out("trace",ios::binary);
        out.write((char*)t.words.data(),size*32);
        return out ? 0 : 3;
    }
    if(size%4 || size>2147483648ull) return 2;
    t.words.resize(size/4);
    if(!in.read((char*)t.words.data(),size)) return 2;
    U first=stoul(argv[3]), after=stoul(argv[4]);
#define ROUTE(n) case n: encode<n>(t.words,first,after); break
    switch(mode) {
        ROUTE(0); ROUTE(1); ROUTE(2); ROUTE(3);
        ROUTE(4); ROUTE(5); ROUTE(6); ROUTE(7);
        default: return 2;
    }
}
