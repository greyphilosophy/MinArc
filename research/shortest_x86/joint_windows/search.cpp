#define MINARC_COLLECT_ONLY
#include "../quant/envelope.cpp"
#include "router.h"
struct CellPair {U a,b;};
static CellPair bins[1<<20];
static Row other[N];
static clocks::Router router;
static bool skip(unsigned i){return i>=first && implied[(i-first)/8];}

// Each step replaces a four-bit group by one selected bit. Keep the
// remaining groups in low bits and the selected bits in their original order.
static void fold(const CellPair *tab,unsigned level,unsigned id){
    if(level==5){
        U q=0;
        unsigned mask=0;
        for(unsigned k=0;k<32;k++){
            q+=std::min(tab[k].a,tab[k].b);
            mask|=unsigned(tab[k].b<tab[k].a)<<k;
        }
        printf("%u %llu %u\n",id,(unsigned long long)q,mask);
        return;
    }
    unsigned n=1u<<(20-3*level), rem=16-4*level;
    std::vector<CellPair> next(n/8);
    for(unsigned choice=0;choice<4;choice++){
        std::fill(next.begin(),next.end(),CellPair{});
        for(unsigned k=0;k<n;k++){
            unsigned j=(k>>4) | (((k>>choice)&1)<<(rem+level));
            next[j].a+=tab[k].a;
            next[j].b+=tab[k].b;
        }
        fold(next.data(),level+1,id|(choice<<(2*level)));
    }
}
static void search(){
    static int ring[524288];
    long long sums[5][4]={};
    U a=0,b=0;
    for(unsigned i=0;i<N;i++){
        unsigned index=0;
        int d=0;
        if(!skip(i)){
            for(int j=0;j<5;j++)for(int k=0;k<4;k++)
                index|=unsigned(sums[j][k]>0)<<(4*j+k);
            unsigned inv=trace[i].y?0:32767;
            int x=loss[trace[i].p^inv],y=loss[other[i].p^inv];
            bins[index].a+=x; bins[index].b+=y;
            a+=x;b+=y;d=x-y;
        }
        for(int j=0;j<5;j++)for(int k=0;k<4;k++)
            sums[j][k]+=d-ring[(i-clocks::span[j][k])&524287];
        ring[i&524287]=d;
    }
    assert(a==66235176952677ull && b==66251196722451ull);
    fold(bins,0,0);
}
static void replay(unsigned id,unsigned mask){
    Coder ac;
    Reader rd;
    CellPair pairs[32]={};
    for(int pass=0;pass<2;pass++){
        __builtin_memset(&router,0,sizeof router);
        for(unsigned i=0;i<N;i++){
            unsigned p=router.predict(trace[i].p,other[i].p,mask);
            unsigned y=trace[i].y;
            if(!skip(i)){
                if(pass) y=rd.read(p);
                else {
                    unsigned key=0,inv=y?0:32767;
                    for(int j=0;j<5;j++)key|=unsigned(router.sums[j]>0)<<j;
                    pairs[key].a+=loss[trace[i].p^inv];
                    pairs[key].b+=loss[other[i].p^inv];
                    ac.add(p,y);
                }
            }
            assert(y==trace[i].y);
            router.advance(y,skip(i),id);
        }
        if(!pass){
            ac.finish("main");
            unsigned char side[4];
            FILE *f=fopen("side","rb");
            assert(f && fread(side,1,4,f)==4);
            fclose(f);
            rd.init("main",side);
        }
    }
    for(auto p:pairs)printf("%llu %llu\n",(unsigned long long)p.a,(unsigned long long)p.b);
}
int main(int argc,char**argv){
    assert(argc==2 || argc==4);
    load();
    FILE *f=fopen(argv[1],"rb");
    assert(f && fread(other,sizeof(Row),N,f)==N && fgetc(f)==EOF);
    fclose(f);
    for(unsigned i=0;i<N;i++)assert(trace[i].y==other[i].y &&
        trace[i].file==other[i].file && other[i].p<32768);
    for(unsigned q=0;q<32768;q++){
        loss[q]=cost(2*q+1);
        assert(loss[q]==clocks::price(q));
    }
    if(argc==2)search();
    else replay(std::stoul(argv[2]),std::stoul(argv[3]));
}
