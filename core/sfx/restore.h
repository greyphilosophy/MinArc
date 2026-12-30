// The restoration program is data. It is interpreted only by this fixed
// transducer. No file paths, native instructions or external state are used.
#include "fields.h"
#ifdef RASTER
#include "raster.h"
#endif
extern "C" const B program[], tile[];
static B restored[RESULT_LENGTH];
#if LEVEL >= 2
static B scratch[RESULT_LENGTH];
#endif
#if LEVEL == 5
static B instructions[PLAN_SIZE];
static unsigned cursor;
static void expandSymbol(B symbol,U rules){
    while(rules){
        const B *r=program+3*--rules+1;
        if(symbol==r[0]){
            expandSymbol(r[1],rules);
            expandSymbol(r[2],rules);
            return;
        }
    }
    if(cursor>=PLAN_SIZE)reject();
    instructions[cursor++]=symbol;
}
#endif

static void restore(const B *source){
#if LEVEL == 5
    U rules=program[0];
    if(rules>32)reject();
    for(U i=1+rules*3;i<PROGRAM_SIZE;i++)expandSymbol(program[i],rules);
    if(cursor!=PLAN_SIZE)reject();
    const B *p=instructions;
#else
    const B *p=program;
#endif
    const B *end=p+PLAN_SIZE;
    U used=0;
    auto read=[&](int bytes){
        U value=0;
        if(end-p<bytes)reject();
        for(int i=0;i<bytes;i++)value|=U(*p++)<<(8*i);
        return value;
    };
    while(p<end){
        U at=read(4),n=read(4);
        if(!n || at>RESULT_LENGTH || n>RESULT_LENGTH-at)reject();
        B *target=restored+at;
#if LEVEL == 1
        constexpr U op=0;
#else
        U op=read(1);
#ifdef RASTER
        if(op==3){
            U w=read(4);
            if(w<8 || w>1024 || n%w)reject();
            raster::run(target,n,w,tile);
            continue;
        }
#endif
#endif
        if(n>LENGTH-used)reject();
        const B *in=source+used;
        used+=n;
        if(op==0){
            for(U i=0;i<n;i++)target[i]=in[i];
        }
#if LEVEL >= 2
        else if(op==2){
            U w=read(4);
            if(!w || n%w)reject();
            for(U j=0;j<n;j+=w)
                for(U k=0;k<w;k++)target[j+k]=in[n-w-j+k];
        }else if(op==1){
            if(n%4)reject();
            for(U i=0;i<n;i++)scratch[i]=in[(i%4)*(n/4)+i/4];
            U groups=read(2),size=0,h=0,x=0;
            const B *runs=p;
            for(U i=0;i<2*groups;i++){
                U len=read(4);
                if(len>n-size)reject();
                size+=len;
                if(!(i&1))x+=len;
            }
            if(size!=n)reject();
            p=runs;
            U out=0;
            for(U i=0;i<2*groups;i++){
                U &from=(i&1)?x:h;
                for(U len=read(4);len;--len)target[out++]=scratch[from++];
            }
            fields::numeric<true>(target,n);
        }else reject();
#endif
    }
    if(used!=LENGTH)reject();
    emit_bytes(restored);
}
