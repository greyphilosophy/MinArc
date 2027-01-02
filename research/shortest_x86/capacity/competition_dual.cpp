// MODE 0 single, 1 parallel, 2 residual, 3 specialized, 4 learned gate, 5 gated pairs.
#ifdef ENCODE
#include <cstdio>
#ifdef GUIDE
#include <cmath>
static double loss[4];
#endif
#else
extern "C" const unsigned char packet[], packet_end[];
#if CORPUS
static constexpr unsigned lengths[]={FILES};
static unsigned char result[LENGTH+sizeof(lengths)];
#elif CUT
static unsigned char result[LENGTH+4];
#else
static unsigned char result[LENGTH];
#endif
static long call(long n,long a=0,unsigned char *b=nullptr,long c=0){
    asm volatile("syscall":"+a"(n):"D"(a),"S"(b),"d"(c):"rcx","r11","memory");
    return n;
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
static_assert(RATE64>=.5f && RATE64<=16);
constexpr int K=MODE==5?4:(MODE==1?PARALLEL:(MODE?2:1));
#ifndef EXPERT_WIDTH
#define EXPERT_WIDTH (256/K)
#endif
constexpr int W=EXPERT_WIDTH;
static_assert(W>0 && W<=256);
static_assert(K==1 || K==2 || K==4 || K==8 || K==16 || K==32 || K==48 || K==64 || K==96 || K==128);
static float rows[K][32768][W], weights[K][256][W], hidden[K][W];
static unsigned short counts[1<<20][2];
static float gates[256];
#if COMPETE
static_assert(MODE==1 && GUIDE==8 && K==32 && COMPETE<=8);
static int previous[256];
#if ADAPT
static float trust[4];
#endif
#endif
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
static U hashKey(U x){return x*2654435761u;}
#ifdef ENCODE
int main(){
#ifdef PROFILE_SECTIONS
    U emitted=0,section=1;
#endif
#else
extern "C" __attribute__((force_align_arg_pointer)) void start(){
    auto src=packet;
    U code=0;
    for(int i=0;i<4;i++)code=code*256+*src++;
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
#if RESET==2
    float regret[K]={};
#endif
#if CORPUS
    // Each word pair specifies the end in learning order and the output
    // offset. The high bit requests a state reset before this run.
    static constexpr U schedule[]={RUNS};
    U run=0,limit=0,dest=0;
#endif
    U lo=0,hi=~0u,h=0;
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
#if CORPUS
        if(pos==limit){
            limit=schedule[run++];
            U address=schedule[run++];
            dest=address&0x7fffffffu;
#if FORGET
            if(address>>31){
                h=0;
                for(auto &state:hidden)for(float &v:state)v=0;
#if FORGET==2
                misses=0;
                for(auto &c:counts)c[0]=c[1]=0;
                for(auto &e:rows)for(auto &r:e)for(float &v:r)v=0;
                for(auto &e:weights)for(auto &r:e)for(float &v:r)v=0;
#endif
            }
#endif
        }
#endif
#if RESET
        if(pos==CUT){
            h=0;
#if RESET==3
            misses=0;
            for(auto &c:counts)c[0]=c[1]=0;
            for(auto &e:rows)for(auto &r:e)for(float &v:r)v=0;
            for(auto &e:weights)for(auto &r:e)for(float &v:r)v=0;
#endif
            for(auto &state:hidden)for(float &v:state)v=0;
#if RESET==2
            // Retain the better output head in each adjacent pair.
            for(int j=0;j<K;j+=2){
                int loser=j+(regret[j]<=regret[j+1]);
                for(auto &node:weights[loser])for(float &v:node)v=0;
            }
#endif
        }
#endif
        U key[3]={h&255,256+(hashKey(h&65535)>>18),16640+(hashKey(h)>>19)};
        for(int j=0;j<K;j++){
#if DIFFER & 4
            key[2]=16640+(hashKey((j&4)?h&0xffffff:h)>>19);
#endif
            U seed=hashKey(h+1+7919*j);
            for(int i=0;i<active;i++){
                seed=1664525*seed+1013904223;
                float x=hidden[j][i]*((DIFFER&2)?((j&2)?.875f:.625f):.75f)+(int(seed>>24)-128)/1024.f;
                for(U k:key)x+=rows[j][k][i];
                hidden[j][i]=x/(1+__builtin_fabsf(x));
            }
        }
#if AUX_END
        U bank=U((h&255)-97)<26;
#if AUX_FOLD
        if(pos==retire){
            for(int j=0;j<K;j++)for(int n=1;n<256;n++)for(int i=0;i<W;i++)
                weights[j][n][i]+=.5f*(extra[0][j][n][i]+extra[1][j][n][i]);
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
#if FUSED_VOTES
            float votes[4]={};
#endif
            for(int j=0;j<K;j++){
                z[j]=dot(hidden[j],weights[j][node]);
                p[j]=logistic(base+z[j]);
#if FUSED_VOTES
                votes[j%4]+=p[j]/8;
#endif
            }
            float q=p[0],gate=.5f;
#ifdef ROUTES
            static constexpr unsigned char groups[256]={ROUTES};
            U route=groups[(h>>(8*(LAG-1)))&255];
#else
            U route=((h&255)>=97&&(h&255)<=122);
#endif
#if ADAPT
            float norm=0;
#if !FUSED_VOTES
            float votes[4]={};
            for(int j=0;j<K;j++) votes[j%4]+=p[j]/8;
#endif
            q=0;
            for(int k=0;k<4;k++){
                float share=logistic(trust[k]);
                q+=share*votes[k];
                norm+=share;
            }
            q/=norm;
#elif MODE==1
            for(int j=1;j<K;j++) q+=p[j];
            q/=K;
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
                    z[j]=logistic(base+z[j]+dot(hidden[j],extra[bank][j][node]));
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
            U prob=1+U(q*65533), mid=lo+((unsigned long long)(hi-lo)*prob>>16);
#ifdef ENCODE
            U y=(byte>>bit)&1;
#ifdef GUIDE
            U part=pos/(LENGTH/4);
            loss[part<3?part:3]-=std::log2((y?prob:65536-prob)/65536.);
#endif
#else
            U y=code<=mid;
#endif
#if PHASE_ERRORS
        misses+=(y!=(prob>=32768));
#endif
#if SAT_BLOCK || defined(SAT_TRACE)
            if(active==W){
                float shortQ=0;
                for(int j=0;j<K;j++)
                    shortQ+=logistic(base+dot(hidden[j],weights[j][node],W/4));
                shortQ/=K;
#if SAT_BLOCK
                gain+=(q-shortQ)*(2*y-q-shortQ);
#endif
#ifdef SAT_TRACE
                float old=0;
                for(int j=0;j<K;j++)old+=logistic(base+dot(hidden[j],frozen[j][node]));
                old/=K;
                loss-=std::log2(y?q:1-q);
                ablation-=std::log2(y?shortQ:1-shortQ);
                frozenLoss-=std::log2(y?old:1-old);
#endif
            }
#endif
#if ADAPT
            // Relative squared error, scored only after decoding this bit.
            for(int k=0;k<4;k++)
                trust[k]=bounded(.99609375f*trust[k]+(votes[k]-q)*(2*y-q-votes[k]));
#endif
            if(y)hi=mid;else lo=mid+1;
            while((lo>>24)==(hi>>24)){
#ifdef ENCODE
                putchar(lo>>24);
#ifdef PROFILE_SECTIONS
                ++emitted;
#endif
#else
                if(src==packet_end)call(60,2);
                code=code*256+*src++;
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
                    float e=p[j]-logistic(base+dot(hidden[j],v,D));
                    for(int i=0;i<D;i++)v[i]+=(RATE64/64.f)*e*hidden[j][i];
                }
#endif
#if AUX_END
                if(pos<retire){
                    float correction=(AUX_RATE/512.f)*(y-z[j]);
                    for(int i=0;i<W;i++)extra[bank][j][node][i]+=correction*hidden[j][i];
                }
#endif
#if COMPETE
                // Four interleaved cohorts share the same early phase.
                int sign=y?1:-1;
                int direction=(j%4==0)?1:(j%4==1)?-1:(j%4==2)?
                    -previous[node]*sign:((q>.375f && q<.625f)?-1:0);
                float scale=guiding?1.f:(8+COMPETE*direction)/8.f;
#endif
#if REUSE
                // The bit is already decoded. Rank each expert by its
                // probability of the actual outcome relative to the mean.
                float delta=p[j]-q;
                bool better=y ? delta>0 : delta<0;
                float step=guiding ? INITIAL/64.f :
                    (RATE64/64.f)*(1.f+(better?REUSE:-REUSE)/128.f);
#endif
#if RESET==2
                if(pos<CUT)regret[j]+=(p[j]-q)*(p[j]+q-2*y);
#endif
                float error=y-((MODE==2&&j)?q:p[j]);
#if GUIDE==8
#if REUSE
                error+=(STEER/4.f)*delta;
#else
                error+=(STEER/4.f)*(p[j]-q);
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
                    float &w=weights[j][node][i];
                    grad[j][i]+=w*error;
#if GUIDE==2
                    if(guiding)w*=.9999f;
#endif
#if GUIDE==8
#if REUSE
                    w+=step*error*hidden[j][i];
#elif COMPETE
                    w+=(scale*(guiding?INITIAL:RATE64)/64.f)*error*hidden[j][i];
#else
                    w+=((guiding?INITIAL:RATE64)/64.f)*error*hidden[j][i];
#endif
#elif GUIDE==3 || GUIDE==6 || GUIDE==7
                    w+=((guiding?(GUIDE==6?5:9):RATE64)/64.f)*error*hidden[j][i];
#else
                    w+=((RATE64+((DIFFER&1)?((j&1)?1:-1):0))/64.f)*error*hidden[j][i];
#endif
                }
            }
            for(U id:ids){
                auto c=counts[id];
                if(++c[y]>=1024){c[0]/=2;c[1]/=2;}
            }
#if COMPETE
            previous[node]=y?1:-1;
#endif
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
            float a=1-__builtin_fabsf(hidden[j][i]);
            for(U k:key)rows[j][k][i]+=.015625f*a*a*grad[j][i];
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
#if RESET==3
        if(pos<CUT)
#endif
        if(guiding && misses>=PHASE_ERRORS)fprintf(stderr,"%u ",pos+1);
#endif
        h=h*256+(node-256);
#if defined(ENCODE) && defined(PROFILE_SECTIONS)
        if(pos+1==section*LENGTH/24){
            fprintf(stderr,"%u\n",emitted);
            ++section;
        }
#endif
#ifndef ENCODE
#if CORPUS
        result[sizeof(lengths)+dest++]=node-256;
#elif CUT
        U dest=REVERSE ? (pos<CUT ? pos+LENGTH-CUT : pos-CUT) : pos;
        result[4+dest]=node-256;
#else
        result[pos]=node-256;
#endif
#endif
    }
#ifdef ENCODE
#ifdef GUIDE
    for(double v:loss)fprintf(stderr,"%.10f ",v);
#endif
    for(int i=0;i<4;i++){putchar(lo>>24);lo<<=8;}
#else
#if CORPUS
    __builtin_memcpy(result,lengths,sizeof(lengths));
#elif CUT
    U first=REVERSE ? LENGTH-CUT : CUT;
    __builtin_memcpy(result,&first,4);
#endif
    for(U off=0;off<sizeof(result);){
        long n=call(1,1,result+off,sizeof(result)-off);
        if(n<=0)call(60,1);
        off+=n;
    }
    call(60,0);
#endif
}
