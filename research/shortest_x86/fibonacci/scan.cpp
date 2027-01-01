#define MINARC_COLLECT_ONLY
#include "../quant/envelope.cpp"
#include "generated.h"

static Row other[N];
static clocks::Router router;

int main(int argc,char**argv){
    assert(argc==3);
    unsigned id=std::stoul(argv[2]);
    load();
    FILE *f=fopen(argv[1],"rb");
    assert(f && fread(other,sizeof(Row),N,f)==N && fgetc(f)==EOF);
    fclose(f);
    for(unsigned q=0;q<32768;q++){
        loss[q]=cost(2*q+1);
        assert(loss[q]==clocks::price(q));
    }
    U cells[64][2]={},mask=0;
    Coder ac;
    Reader rd;
    for(unsigned pass=0;pass<3;pass++){
        __builtin_memset(&router,0,sizeof router);
        for(unsigned i=0;i<N;i++){
            bool skip=i>=first && implied[(i-first)/8];
            unsigned y=trace[i].y, a=trace[i].p,b=other[i].p;
            assert(other[i].y==y && other[i].file==trace[i].file && b<32768);
            unsigned p=router.predict(a,b,mask);
            int d=0;
            if(!skip){
                if(pass==2) assert(rd.read(p)==y);
                if(pass==1) ac.add(p,y);
                unsigned inv=y?0:32767;
                int x=loss[a^inv],z=loss[b^inv];
                d=x-z;
                if(!pass){
                    cells[router.key()][0]+=x;
                    cells[router.key()][1]+=z;
                }
            }
            router.update(d,id);
        }
        if(!pass){
            for(unsigned k=0;k<64;k++){
                mask|=U(cells[k][1]<cells[k][0])<<k;
                printf("%llu %llu\n",(unsigned long long)cells[k][0],(unsigned long long)cells[k][1]);
            }
        }else if(pass==1){
            ac.finish("main");
            unsigned char side[4];
            FILE *s=fopen("side","rb");
            assert(s && fread(side,1,4,s)==4);
            fclose(s);
            rd.init("main",side);
        }
    }
}
