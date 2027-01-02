// MODE 0 single, 1 parallel, 2 residual, 3 specialized, 4 learned gate, 5 gated pairs.
#ifdef ENCODE
#include <cstdio>
#ifdef TOKEN_TRACE
static FILE *traceFile;
#endif
#ifdef GUIDE
#include <cmath>
static double loss[4];
#ifdef FROZEN_LOO
static double omitted[72][4];
#endif
#endif
#elif !defined(GENERAL_STREAM)
extern "C" const unsigned char packet[], packet_end[];
static unsigned char result[LENGTH];
static long call(long n,long a=0,unsigned char *b=nullptr,long c=0){
#ifdef __aarch64__
    register long x8 asm("x8")=n==60?93:64;
    register long x0 asm("x0")=a;
    register unsigned char *x1 asm("x1")=b;
    register long x2 asm("x2")=c;
    asm volatile("svc 0":"+r"(x0):"r"(x8),"r"(x1),"r"(x2):"memory","cc");
    return x0;
#else
    asm volatile("syscall":"+a"(n):"D"(a),"S"(b),"d"(c):"rcx","r11","memory");
    return n;
#endif
}
#endif
using U=unsigned;
#ifndef DIFFER
#define DIFFER 0
#endif
static_assert(DIFFER>=0 && DIFFER<16);

#ifndef PARALLEL
#define PARALLEL 2
#endif
#ifndef RATE64
#define RATE64 2
#endif
static_assert(RATE64>=1 && RATE64<=16);
constexpr int K=MODE==5?4:(MODE==1?PARALLEL:(MODE?2:1));
#ifndef EXPERT_WIDTH
#define EXPERT_WIDTH (256/K)
#endif
constexpr int W=EXPERT_WIDTH;
#ifdef SPARK512
static_assert((W==512 || W==8) && K>=32 && K<=512 && PARALLEL+8*(BANKS-1)==512);
#else
static_assert(W>0 && W<=256);
static_assert(K==1 || K==2 || K==4 || K==8 || K==16 || K==32 || K==48 || K==64 || K==96 || K==128);
#endif
#ifndef BANKS
#define BANKS 1
#endif
#if BANKS != 1
static_assert(MODE==1 && K>=8 && GUIDE==8 && !TRANSFER && !SAT_BLOCK && !AUX_END);
#ifndef SPARK512
static_assert(BANKS==2 || BANKS==4 || BANKS==8 || BANKS==16);
#endif
#endif
constexpr int available=K+8*(BANKS-1);
static float rows[available][32768][W], weights[available][256][W], hidden[available][W];
static unsigned short counts[1<<20][2];
static float gates[256];
#if AUX_END
static_assert(MODE==1 && AUX_END<=4 && !TRANSFER && !SAT_BLOCK);
static float extra[2][K][256][W];
constexpr U retire=(LENGTH/4)*AUX_END+(AUX_END==4?LENGTH%4:0);
#endif
static float bounded(float x){return x<-15?-15:x>15?15:x;}
static float logistic(float x){
    int bits=1065353216-int(bounded(x)*8388608);
    return 1/(1+__builtin_bit_cast(float,bits));
}
static float logit(float p){
    return (__builtin_bit_cast(int,p)-__builtin_bit_cast(int,1-p))/8388608.f;
}
#ifndef SAT_BLOCK
#define SAT_BLOCK 0
#endif
#if SAT_BLOCK || TRANSFER
static_assert(MODE==1 && W>=4);
static int active;
#else
constexpr int active=W;
#endif
#ifdef SAT_TRACE
#include <cmath>
static float frozen[K][256][W];
#endif
static float dot(float *a,float *b,int n=active){
    float x=0;
    for(int i=0;i<n;i++)x+=a[i]*b[i];
    return x;
}
#if TRANSFER
#include "transfer.h"
#endif
#ifdef CAPACITY_TRACE
#include "diagnostics.h"
#endif
#if MATCH_FEATURE
// Entries point at the next byte after an earlier four-byte context.
static U last[1<<18];
#if defined(ENCODE) && !defined(GENERAL_STREAM)
static unsigned char result[LENGTH];
#endif
#endif
static U hashKey(U x){return x*2654435761u;}
#ifdef GENERAL_STREAM
int main(){
    const U LENGTH=length();
#ifndef ENCODE
#ifndef GENERAL_SYNTH
    U code=0;
    for(int i=0;i<4;i++)code=code*256+nextByte();
#endif
#endif
#elif defined(ENCODE)
int main(){
#ifdef TOKEN_TRACE
    traceFile=fopen("observed.bin","wb");
    if(!traceFile)return 2;
#endif
#ifdef PROFILE_SECTIONS
    U emitted=0,section=1;
#endif
#else
extern "C"
#ifndef __aarch64__
__attribute__((force_align_arg_pointer))
#endif
void start(){
    auto src=packet;
#ifndef GENERAL_SYNTH
    U code=0;
    for(int i=0;i<4;i++)code=code*256+*src++;
#endif
#endif
#ifdef GENERAL_SYNTH
#ifdef GENERAL_STREAM
    auto readPlan=[](){return nextByte();};
#else
    auto readPlan=[&]()->U{if(src==packet_end)call(60,2);return *src++;};
#endif
    // Profile fixes W. Each prior byte addresses one expert/coordinate.
    unsigned char routes[256];
    for(auto &r:routes)r=readPlan();
    U cuts[255], keep[255], documents=readPlan(), cursor=0;
    for(U i=0;i<documents;i++){
        U packed=0;
        for(U b=0;b<32;b+=8)packed|=readPlan()<<b;
        cuts[i]=packed>>1;
        keep[i]=packed&1;
    }
    static constexpr unsigned char bands[]={7,1,0,4,0,8,0};
    spectral::load(bands);
#ifndef ENCODE
    U code=0;
    for(int i=0;i<4;i++)code=code*256+readPlan();
#endif
#endif
#if SAT_BLOCK
    bool wide=true;
    float gain=0;
    float peak=0;
#endif
#ifdef SAT_TRACE
    U sectionId=1;
    double loss=0, ablation=0, frozenLoss=0;
#endif
#if PHASE_ERRORS
    U misses=0;
#endif
#if BOOST
    U fast[K],slow[K],persist[K]={},cool[K]={},left[K]={};
    for(int j=0;j<K;j++)fast[j]=slow[j]=1024;
#ifdef ENCODE
    U alarms[K]={};
#endif
#endif
    U lo=0,hi=~0u,h=0;
#if MATCH_FEATURE
    U match=0;
#endif
    for(U pos=0;pos<LENGTH;pos++){
#ifdef ENCODE
        int byte=getchar();
        if(byte<0)return 1;
#endif
#if SAT_BLOCK
        // Frozen tail. Probe it for the first eighth of each narrow block.
        active=(wide || pos%SAT_BLOCK<SAT_BLOCK/8)?W:W/4;
#endif
#if TRANSFER
        resizeAt(pos);
#endif
#ifdef GENERAL_SYNTH
        if(cursor<documents && pos==cuts[cursor]){
            // Always keep learned embeddings. Retire transient state and
            // discount output heads across a distribution change.
            for(int j=0;j<K;j++){
                for(int i=0;i<W;i++)hidden[j][i]=0;
                if(!keep[cursor])for(auto &row:weights[j])
                    for(float &w:row)w*=.5f;
            }
            ++cursor;
            h=0;
            match=0;
        }
        U routeId=routes[h&255];
#endif
        // Retain K-8 shared slots. The final eight address one persistent
        // bank chosen entirely from preceding decoded bytes.
#ifdef SPARK512
        auto slot=[&](int j){return j<K-8 ? j : j+8*int((h&65535)%BANKS);};
#else
        auto slot=[&](int j){return j<K-8 ? j : j+8*int(hashKey(h&255)%BANKS);};
#endif
#ifdef OMIT_SLOT
        static_assert(MODE==1 && K==64 && BANKS==2 && W==30 && GUIDE==8);
        static_assert(OMIT_SLOT>=0 && OMIT_SLOT<72);
        const int omit=OMIT_SLOT<56 ? OMIT_SLOT :
            (slot(56)==(OMIT_SLOT&~7) ? 56+(OMIT_SLOT&7) : K);
#endif
#if MATCH_FEATURE
        U &matchSlot=last[hashKey(h)>>14];
        if(!match){
            match=matchSlot;
            U context=0;
            if(match){
                for(U t=4;t;t--)context=context*256+result[match-t];
                if(context!=h)match=0;
            }
        }
        if(pos>=4)matchSlot=pos;
        // The unused embedding rows start at 16640 + 8192.
        U feature=match?24832+result[match]:0;
#endif
#ifdef GENERAL_PHRASES
        static unsigned tags[1<<17];
        static unsigned char continuation[1<<17], strength[1<<17];
        static unsigned char ring[WINDOW];
        static U context, novelty;
        U index=hashKey(context)>>15;
        U level=strength[index], guess=continuation[index];
        bool phraseMatch=tags[index]==context && level;
#endif
        U key[3]={h&255,256+(hashKey(h&65535)>>18),16640+(hashKey(h)>>19)};
        for(int j=0;j<K;j++){
#if DIFFER & 4
            key[2]=16640+(hashKey((j&4)?h&0xffffff:h)>>19);
#endif
#if defined(OMIT_SLOT) && !defined(ISOLATED)
            if(j==omit)continue;
#endif
            U seed=hashKey(h+1+7919*slot(j));
            for(int i=0;i<active;i++){
                seed=1664525*seed+1013904223;
                float x=hidden[slot(j)][i]*((DIFFER&2)?((j&2)?.875f:.625f):.75f)+(int(seed>>24)-128)/1024.f;
#ifdef GENERAL_SYNTH
                if(U(j*W+i)==routeId)x+=.5f;
#endif
                for(U k:key)x+=rows[slot(j)][k][i];
#if MATCH_FEATURE
                if(feature)x+=rows[slot(j)][feature][i];
#endif
                hidden[slot(j)][i]=x/(1+__builtin_fabsf(x));
            }
        }
#if AUX_END
        U bank=U((h&255)-97)<26;
#if AUX_FOLD
        if(pos==retire){
            for(int j=0;j<K;j++)for(int n=1;n<256;n++)for(int i=0;i<W;i++)
                weights[slot(j)][n][i]+=.5f*(extra[0][j][n][i]+extra[1][j][n][i]);
        }
#endif
#endif
#ifdef GUIDE
#if PHASE_ERRORS
        // At byte entry only completed decision errors are visible.
        bool guiding=misses<PHASE_ERRORS;
#else
        bool guiding=STOP==4 || pos<(LENGTH/4)*STOP;
#endif
#endif
#if BOOST
        U surprise[K]={};
#endif
        float grad[K][W]={};
        U node=1;
        for(int bit=7;bit>=0;bit--){
            U ids[5];
            float prior=.5f;
            for(int k=0;k<5;k++){
                U ctx=k==4?h:h&((1u<<(8*k))-1);
                U id=ids[k]=hashKey(ctx^(node*7919+k*123457))>>12;
                auto c=counts[id];
                prior=(c[1]+3*prior)/(c[0]+c[1]+3);
                prior=prior<.0001f?.0001f:prior>.9999f?.9999f:prior;
            }
            float base=logit(prior), z[K],p[K];
#ifdef GENERAL_PHRASES
            if(phraseMatch && ((256+guess)>>(bit+1))==node){
                float bonus=level*.25f;
                base+=((guess>>bit)&1)?bonus:-bonus;
            }
#endif
            for(int j=0;j<K;j++){
#if defined(OMIT_SLOT) && !defined(ISOLATED)
                if(j==omit){p[j]=0;continue;}
#endif
                z[j]=dot(hidden[slot(j)],weights[slot(j)][node]);
                p[j]=logistic(base+z[j]);
            }
#ifdef ISOLATED
            // No other lane reads this physical slot. Keep its local
            // arithmetic to save branches, but do not let it vote.
            static_assert(DIFFER==12 && !TRANSFER && !AUX_END && !SAT_BLOCK);
            if(omit<K)p[omit]=0;
#endif
            float q=p[0],gate=.5f;
#ifdef ROUTES
            static constexpr unsigned char groups[256]={ROUTES};
            U route=groups[(h>>(8*(LAG-1)))&255];
#else
            U route=((h&255)>=97&&(h&255)<=122);
#endif
#if MODE==1
            for(int j=1;j<K;j++) q+=p[j];
#ifdef OMIT_SLOT
            q/=(K-(omit<K));
#else
            q/=K;
#endif
#elif MODE==2
            q=logistic(base+z[0]+z[1]);
#elif MODE==3
            q=p[route];
#elif MODE==4 || MODE==5
#if MODE==5
            float left=(p[0]+p[1])*.5f, right=(p[2]+p[3])*.5f;
#else
            float left=p[0], right=p[1];
#endif
            gate=logistic(gates[node]);
            q=left+gate*(right-left);
#endif
#if AUX_END
            if(pos<retire){
                q=0;
                for(int j=0;j<K;j++){
                    z[j]=logistic(base+z[j]+dot(hidden[slot(j)],extra[bank][j][node]));
                    q+=z[j];
                }
                q/=K;
            }
#endif
#if GUIDE==4
            q=0;
            for(float v:p)q+=v;
            q/=K;
#endif
            U prob=1+U(q*65533);
#ifdef GENERAL_SYNTH
            prob=spectral::forecast(prob,65536);
#endif
            U mid=lo+((unsigned long long)(hi-lo)*prob>>16);
#ifdef ENCODE
            U y=(byte>>bit)&1;
#ifdef CAPACITY_TRACE
            diagnostics::observe(p,base,node,y,slot);
#endif
#ifdef TOKEN_TRACE
            unsigned short observed=y?prob:65536-prob;
            fwrite(&observed,2,1,traceFile);
#endif
#ifdef GUIDE
            U part=pos/(LENGTH/4);
            loss[part<3?part:3]-=std::log2((y?prob:65536-prob)/65536.);
#ifdef FROZEN_LOO
            // Match each deletion's original left-to-right float summation.
            static_assert(K==64 && BANKS==2);
            float sums[K]={};
            for(int i=0;i<K;i++)
                for(int j=0;j<K;j++)sums[j]+=i==j?0.f:p[i];
            double ref=std::log2((y?prob:65536-prob)/65536.);
            for(int j=0;j<K;j++){
                U alt=1+U((sums[j]/(K-1))*65533);
                omitted[slot(j)][part<3?part:3]+=ref-std::log2((y?alt:65536-alt)/65536.);
            }
#endif
#endif
#else
            U y=code<=mid;
#endif
#ifdef GENERAL_SYNTH
            spectral::learn(y);
#endif
#if PHASE_ERRORS
        misses+=(y!=(prob>=32768));
#endif
#if SAT_BLOCK || defined(SAT_TRACE)
            if(active==W){
                float shortQ=0;
                for(int j=0;j<K;j++)
                    shortQ+=logistic(base+dot(hidden[slot(j)],weights[slot(j)][node],W/4));
                shortQ/=K;
#if SAT_BLOCK
                gain+=(q-shortQ)*(2*y-q-shortQ);
#endif
#ifdef SAT_TRACE
                float old=0;
                for(int j=0;j<K;j++)old+=logistic(base+dot(hidden[slot(j)],frozen[j][node]));
                old/=K;
                loss-=std::log2(y?q:1-q);
                ablation-=std::log2(y?shortQ:1-shortQ);
                frozenLoss-=std::log2(y?old:1-old);
#endif
            }
#endif
            if(y)hi=mid;else lo=mid+1;
            while((lo>>24)==(hi>>24)){
#ifdef ENCODE
                putchar(lo>>24);
#ifdef PROFILE_SECTIONS
                ++emitted;
#endif
#else
#ifdef GENERAL_STREAM
                code=code*256+nextByte();
#else
                if(src==packet_end)call(60,2);
                code=code*256+*src++;
#endif
#endif
                lo<<=8;hi=hi*256+255;
            }
#if MODE==4 || MODE==5
            gates[node]=bounded(gates[node]+.125f*(y-q)*(right-left));
#endif
            for(int j=0;j<K;j++){
                if(MODE==3&&route!=U(j))continue;
#if TRANSFER==4
                if(pos<cut){
                    auto v=student[j][node];
                    float e=p[j]-logistic(base+dot(hidden[slot(j)],v,D));
                    for(int i=0;i<D;i++)v[i]+=(RATE64/64.f)*e*hidden[slot(j)][i];
                }
#endif
#if AUX_END
                if(pos<retire){
                    float correction=(AUX_RATE/512.f)*(y-z[j]);
                    for(int i=0;i<W;i++)extra[bank][j][node][i]+=correction*hidden[slot(j)][i];
                }
#endif
#if defined(OMIT_SLOT) && !defined(ISOLATED)
                if(j==omit)continue;
#endif
#if BOOST
                // Linear interpolation of -log2 on each binary exponent interval.
                float observed=y?p[j]:1.f-p[j];
                U raw=__builtin_bit_cast(U,observed);
                surprise[j]+=(127u<<9)-((observed>1.f/65536?raw:(111u<<23))>>14);
#endif
                float error=y-((MODE==2&&j)?q:p[j]);
#if GUIDE==8
                error+=(STEER/4.f)*(p[j]-q);
#ifdef CAPACITY_TRACE
                diagnostics::flips+=error*(y-p[j])<0;
#endif
#elif GUIDE==7
                error+=.25f*(p[j]-q);
#endif
#if GUIDE==1
                if(guiding)error+=.25f*(p[j]-q);
#elif GUIDE==4
                if(guiding)error+=.5f*(z[j]-p[j]);
#endif
#if DIFFER & 8
                // Reweight the loss by previous byte class, before both updates.
#ifdef ROUTES
                error*=(U(j<SPLIT)==route)?1.5f:.5f;
#else
                error*=((j>>3&1)==route)?1.5f:.5f;
#endif
#endif
                for(int i=0;i<active;i++){
                    float &w=weights[slot(j)][node][i];
                    grad[j][i]+=w*error;
#if GUIDE==2
                    if(guiding)w*=.9999f;
#endif
#if BOOST
                    w+=((guiding?INITIAL:(left[j]?BOOST:RATE64))/64.f)*error*hidden[slot(j)][i];
#elif GUIDE==8
                    w+=((guiding?INITIAL:RATE64)/64.f)*error*hidden[slot(j)][i];
#elif GUIDE==3 || GUIDE==6 || GUIDE==7
                    w+=((guiding?(GUIDE==6?5:9):RATE64)/64.f)*error*hidden[slot(j)][i];
#else
                    w+=((RATE64+((DIFFER&1)?((j&1)?1:-1):0))/64.f)*error*hidden[slot(j)][i];
#endif
                }
            }
            for(U id:ids){
                auto c=counts[id];
                if(++c[y]>=1024){c[0]/=2;c[1]/=2;}
            }
            node=node*2+y;
        }
        for(int j=0;j<K;j++)for(int i=0;i<active;i++){
#if DIFFER & 4
            key[2]=16640+(hashKey((j&4)?h&0xffffff:h)>>19);
#endif
#if GUIDE==5
            if(guiding && !(j&1)){
                float d=(grad[j+1][i]-grad[j][i])*.125f;
                grad[j][i]+=d;
                grad[j+1][i]-=d;
            }
#endif
#if defined(OMIT_SLOT) && !defined(ISOLATED)
            if(j==omit)continue;
#endif
            float a=1-__builtin_fabsf(hidden[slot(j)][i]);
#if MATCH_FEATURE
            if(feature)rows[slot(j)][feature][i]+=.015625f*a*a*grad[j][i];
#endif
            for(U k:key)rows[slot(j)][k][i]+=.015625f*a*a*grad[j][i];
        }
#if SAT_BLOCK
        if((pos+1)%SAT_BLOCK==0){
#if SAT_DECAY==2
            wide=pos<LENGTH/2;
#elif SAT_DECAY==3
            wide=(pos/SAT_BLOCK)%2!=0;
#elif SAT_DECAY
            float score=wide?gain:8*gain;
            peak=score>peak?score:peak*.95f;
            wide=score>peak*.8f;
#else
            wide=gain>0;
#endif
#ifdef ENCODE
            if(!wide)fputc(78,stderr);else fputc(87,stderr);
#endif
            gain=0;
        }
#endif
#ifdef SAT_TRACE
        if(pos%64==0){
            fwrite(hidden,sizeof hidden,1,stderr);
            fwrite(grad,sizeof grad,1,stderr);
        }
        if(pos+1==sectionId*LENGTH/24){
            double stats[]={loss,ablation,frozenLoss};
            fwrite(stats,sizeof stats,1,stderr);
            __builtin_memcpy(frozen,weights,sizeof weights);
            loss=ablation=frozenLoss=0;
            ++sectionId;
        }
#endif
#if PHASE_ERRORS && defined(ENCODE)
        if(guiding && misses>=PHASE_ERRORS)fprintf(stderr,"%u ",pos+1);
#endif
#if BOOST
        // Only completed bytes can affect future learning rates.
        for(int j=0;j<K;j++){
            fast[j]=(31*fast[j]+surprise[j])/32;
            slow[j]=(511*slow[j]+surprise[j])/512;
            bool high=20*fast[j]>20*slow[j]+37*512;
            persist[j]=(63*persist[j]+512*U(high))/64;
            if(left[j])--left[j];
            if(cool[j])--cool[j];
            else if(!guiding && pos>=4096 && high && persist[j]>=PERSIST){
                slow[j]=fast[j];
                persist[j]=0;
                cool[j]=4096;
                left[j]=1024;
#ifdef ENCODE
                ++alarms[j];
#endif
            }
        }
#endif
        h=h*256+(node-256);
#if defined(ENCODE) && defined(PROFILE_SECTIONS)
        if(pos+1==section*LENGTH/24){
            fprintf(stderr,"%u\n",emitted);
            ++section;
        }
#endif
#if MATCH_FEATURE
#ifdef GENERAL_PHRASES
        U observed=node-256;
        bool hit=phraseMatch && guess==observed;
#if ADAPT
        novelty=novelty-(novelty>>6)+(hit?0:64);
        U penalty=novelty>3072?3:1;
#else
        U penalty=1;
#endif
        if(hit) strength[index]=level<7?level+1:7;
        else if(level>penalty) strength[index]=level-penalty;
        else {
            tags[index]=context;
            continuation[index]=observed;
            strength[index]=1;
        }
        // Polynomial rolling hash modulo 2^32, evict the oldest byte.
        constexpr U power=[](){U x=1;for(int i=0;i<WINDOW;i++)x*=257;return x;}();
        context=context*257+observed-power*ring[pos%WINDOW];
        ring[pos%WINDOW]=observed;
#endif
        match=(MATCH_FEATURE==2 && match && result[match]==node-256)?match+1:0;
#endif
#if !defined(ENCODE) || MATCH_FEATURE
        result[pos]=node-256;
#endif
    }
#ifdef ENCODE
#ifdef GUIDE
#if BOOST
    for(U n:alarms)fprintf(stderr,"%u ",n);
#endif
    for(double v:loss)fprintf(stderr,"%.10f ",v);
#ifdef FROZEN_LOO
    for(auto &row:omitted)for(double v:row)fprintf(stderr,"%.10f ",v);
#endif
#endif
#ifdef CAPACITY_TRACE
    diagnostics::report();
#endif
#ifdef TOKEN_TRACE
    if(fclose(traceFile))return 3;
#endif
    for(int i=0;i<4;i++){putchar(lo>>24);lo<<=8;}
#ifdef GENERAL_STREAM
    return getchar()!=EOF || fflush(stdout)!=0 || ferror(stdout);
#endif
#elif defined(GENERAL_STREAM)
    if(getchar()!=EOF || ferror(stdin))return 2;
    return fwrite(result,1,LENGTH,stdout)!=LENGTH || fflush(stdout)!=0;
#else
#ifdef TOKEN_OUTPUT
    // Prefix contains an escape byte and sixteen four-byte phrases.
    static unsigned char restored[TOKEN_OUTPUT];
    U used=0;
    for(U i=65;i<LENGTH;){
        U c=result[i++], id=0;
        if(c==result[0]){
            if(i==LENGTH)call(60,2);
            id=result[i++];
        }
        if(id>16 || used+(id?4:1)>TOKEN_OUTPUT)call(60,2);
        if(id)for(U j=0;j<4;++j)restored[used++]=result[4*id-3+j];
        else restored[used++]=c;
    }
    if(used!=TOKEN_OUTPUT)call(60,2);
    auto output=restored;
    constexpr U size=TOKEN_OUTPUT;
#else
    auto output=result;
    constexpr U size=LENGTH;
#endif
    for(U off=0;off<size;){
        long n=call(1,1,output+off,size-off);
        if(n<=0)call(60,1);
        off+=n;
    }
    call(60,0);
#endif
}
