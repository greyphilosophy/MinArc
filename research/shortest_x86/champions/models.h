// Included inside Expert. All state starts at zero in both implementations.
U partial;
#if FAMILY & 1
// Each context holds four observed whole successors, including their delimiter.
// Keys use the preceding word alone and a pair of words. Collisions are pooled.
struct Successor { unsigned char bytes[24]; };
static inline Successor words[16384][4];
Successor current;
U length, previous, older, tokenHash;
U context(U j) {
    return ((previous + j * 65537u * older) * 2654435761u >> 19) + j*8192;
}
float lexical(U pre) {
    if(length>=24) return 0;
    int mass[2]={1,1};
    for(U j=0;j<2;j++)for(auto &s:words[context(j)]){
        if(!s.bytes[0]) continue;
        U i=0;
        while(i<length && s.bytes[i]==current.bytes[i]) ++i;
        if(i!=length)continue;
        U v=256+s.bytes[i];
        while(v>2*pre+1)v>>=1;
        if((v>>1)==pre)mass[v&1]+=1+j;
    }
    return stretchOdds((4096*mass[1])/(mass[0]+mass[1]));
}
void finishByte(U c){
    if(length<24)current.bytes[length]=c;
    if(((c|32)-97u)<26){
        ++length;
        tokenHash=tokenHash*33+c;
    }else if(length){
        if(length<24)for(U j=0;j<2;j++){
            auto &bucket=words[context(j)];
            for(int i=3;i>0;i--)bucket[i]=bucket[i-1];
            bucket[0]=current;
        }
        older=previous;previous=tokenHash;
        tokenHash=length=0;
    }
}
#endif
#if FAMILY & 2
// Distance-weighted retrieval of a successor from quantized recurrent scores.
struct Memory { signed char point[8]; U next; };
Memory query;
static inline Memory historyRows[256][32];
U head[256],lastByte;
float retrieval(U pre){
    int mass[2]={1,1};
    for(auto &s:historyRows[lastByte]){
        U v=s.next;
        if(!v)continue;
        while(v>2*pre+1)v>>=1;
        if((v>>1)!=pre)continue;
        int d=0;
        for(int i=0;i<8;i++){
            int r=query.point[i]-s.point[i];d+=r*r;
        }
        mass[v&1]+=1024/(16+d);
    }
    return stretchOdds(4096*mass[1]/(mass[0]+mass[1]));
}
#endif
#if FAMILY & 4
// Decayed odds calibration by the teacher's confidence and prefix.
float adjust[4096],*bin;
#endif
#if FAMILY & 8
// Decaying local evidence for PPM versus the uncorrected teacher.
float evidence[256],*posterior,ppmBit,teacherBit;
#endif
#if FAMILY & 16
// Competing runs indexed by paired history and current prefix.
struct RunStat { U key,count,symbol; };
static inline RunStat runs[65536];
U runKey;
RunStat *run;
#endif
float champion(U pre,U p,U file){
    partial=pre;
    float out=0;
#if FAMILY & 1
    if(file<10)out+=lexical(pre);
#endif
#if FAMILY & 2
    out+=retrieval(pre);
#endif
#if FAMILY & 4
    bin=adjust+16*pre+(p>>8);
    out+=*bin;
#endif
#if FAMILY & 8
    posterior=evidence+pre;
    teacherBit=(p+.5f)/4096;
    ppmBit=features[16]+features[0];
    Bits g;
    float z=ppmBit>11?11:ppmBit< -11?-11:ppmBit;
    g.i=0x3f800000+int(z*8388608);
    ppmBit=g.f/(1+g.f);
    out+=*posterior*features[16]*.125f;
#endif
#if FAMILY & 16
    runKey=(hist&65535)*257+pre;
    run=runs+((runKey*2654435761u)>>16);
    if(run->key==runKey)out+=(run->symbol?1.f:-1.f)*int(run->count);
#endif
    return out;
}
void observed(U bit){
#if FAMILY & 1
    if(partial>=128)finishByte(hist&255);
#endif
#if FAMILY & 2
    if(partial>=128){
        query.next=256+(hist&255);
        historyRows[lastByte][head[lastByte]++&31]=query;
        lastByte=hist&255;
        for(int i=0;i<8;i++){
            float r=query.point[i]*.75f+hidden[i]*32;
            query.point[i]=int(r>63?63:r< -63?-63:r);
        }
    }
#endif
#if FAMILY & 4
    *bin=.984375f*(*bin)+(bit-finalP)*.5f;
#endif
#if FAMILY & 8
    float v=.96875f*(*posterior)+(2.f*bit-1)*(ppmBit-teacherBit);
    *posterior=v>4?4:v< -4?-4:v;
#endif
#if FAMILY & 16
    if(run->key!=runKey||run->symbol!=bit)*run={runKey,1,bit};
    else if(run->count<8)++run->count;
#endif
}
