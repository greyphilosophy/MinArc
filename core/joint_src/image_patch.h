#pragma once
// A bounded extension of the standalone matcher's exact 13-bit context.
// Two rows already decoded and three bits on the left select a bucket.
// Up to 256 recent strips from the eight preceding rows vote on this bit.
namespace image {
struct Dictionary {
    struct Record { uint64_t a,b; };
    struct Bucket {
        Record history[256];
        B labels[256];
        U size=0, next=0;
    };
    vector<unique_ptr<Bucket>> directory;
    Bucket *bucket=nullptr;
    Record pending{};
    explicit Dictionary(bool enable):directory(enable?8192:0){}
    static int lg(U n){
        int k=31-__builtin_clz(n);
        return 8*k+int((uint64_t(n)*8)>>k)-8;
    }
    template<class Window>
    bool predict(Window window,U stride,U left,U up,U two,int &vote,int &gap){
        vote=gap=0;
        U key=(left&7)|(((up>>5)&63)<<3)|(((two>>6)&15)<<9);
        if(directory.empty()||!key||key==8191)return false;
        auto &ptr=directory[key];
        if(!ptr)ptr=make_unique<Bucket>();
        bucket=ptr.get();
        pending={};
        for(U j=1;j<=4;j++){
            pending.a=(pending.a<<16)|window(j*stride-8);
            pending.b=(pending.b<<16)|window((j+4)*stride-8);
        }
        U sums[2]={1,1};
        int nearest[2]={128,128};
        for(U j=0;j<bucket->size;j++){
            auto &old=bucket->history[j];
            auto a=old.a^pending.a;
            int d=__builtin_popcountll(a)+__builtin_popcountll(old.b^pending.b)
                 +__builtin_popcountll(a&0x1ff01ff01ff01ff0ULL);
            int bit=bucket->labels[j];
            nearest[bit]=min(nearest[bit],d);
            if(d<54)sums[bit]+=(1u<<17)>>(d/3);
        }
        vote=lg(sums[1])-lg(sums[0]);
        gap=nearest[0]-nearest[1];
        return true;
    }
    void learn(int bit){
        U j=bucket->next;
        bucket->history[j]=pending;
        bucket->labels[j]=bit;
        bucket->size=min(256u,bucket->size+1);
        bucket->next=(j+1)&255;
    }
};
}
