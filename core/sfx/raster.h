// A separate binary arithmetic stream for highly correlated packed rows.
// All context bits precede the current bit. Missing neighbors are zero.
namespace raster {
using Byte=unsigned char;
using Word=unsigned;
static Byte table[1<<21][2];
#ifdef MINARC_WIDE_RASTER
constexpr int Radius=3840, Banks=1025, Gain=13;
#else
constexpr int Radius=2048, Banks=34, Gain=14;
#endif
#ifdef MINARC_MULTISCALE
constexpr int Features=20;
#else
constexpr int Features=12;
#endif
static int weights[Banks][Features];
static int odds[256],probability[2*Radius+1];

static void run(Byte *data,Word n,Word width,const Byte *packet){
    for(int i=0;i<256;i++){
        Word v=4*i+1;
        int k=31-__builtin_clz(v);
        odds[i]=k*16+((v<<4)>>k)-16;
    }
    unsigned long v=1ul<<30;
    for(int i=0;i<=Radius;i++){
        unsigned long a=v>>12;
        int p=int((a*65536)/(a+(1<<18)));
        probability[Radius+i]=p;
        probability[Radius-i]=65536-p;
        v+=(v*2843+524288)>>20;
    }
    Word low=0,high=~0u,code=0;
#ifndef PACK_FIELDS
    for(int k=0;k<4;k++)code=code*256+*packet++;
#endif
    const Word stride=8*width;
    for(Word i=0;i<n*8;i++){
        auto window=[&](Word lag){
            if(i<lag || i-lag<16)return 0u;
            Word j=i-lag;
            Word p=j/8;
            return (((data[p-2]<<16)|(data[p-1]<<8)|data[p])>>(8-(j&7)))&65535u;
        };
        Word left=window(0),up=window(stride-8),two=window(2*stride-8);
        Word a=up>>6,b=two>>6;
#ifdef MINARC_MULTISCALE
        Word three=window(3*stride-8),four=window(4*stride-8);
#ifdef DISCOVERY_ROW
        Word eight=window(DISCOVERY_ROW*stride-DISCOVERY_SHIFT);
#else
        Word eight=window(8*stride-8);
#endif
#endif
        Word keys[]={left,up,two, (left&7)+(a&31)*8,
            (left&31)+(a&127)*32, (left&127)+(a&511)*128,
            (left&7)+(a&31)*8+(b&31)*256,
            (left&15)+(a&127)*16+(b&127)*2048,
            (left&3)+((a>>1)&7)*4+((b>>1)&7)*32,
            (up^two), (left&255)*65536u+up, (two<<16)+up,
#ifdef MINARC_MULTISCALE
            three, four, eight, (up^four), (up<<16)+three,
            (a&31)+((b&31)<<5)+(((three>>6)&31)<<10),
            (left&15)+((up&255)<<4)+((two&255)<<12),
            (left&15)+((up>>8)<<4)+((two>>8)<<12)
#endif
        };
#ifdef DISCOVERY_ROW
        // Change radius and relative diagonal offsets together.
        keys[15]=(three>>DISCOVERY_SHIFT)^(up<<8);
        keys[16]=(left&63)+((a&63)<<6)+((b&63)<<12)+(((three>>6)&63)<<18);
        keys[18]=(left&15)+(((up>>DISCOVERY_SHIFT)&63)<<4)+((two&63)<<10);
        keys[19]=(left&15)+((up&63)<<4)+(((two>>DISCOVERY_SHIFT)&63)<<10);
#endif
        Byte *rows[Features];
        int x[Features],sum=0;
#ifdef MINARC_WIDE_RASTER
        int *local=weights[1+(keys[4]&1023)];
#else
        int *local=weights[1+(keys[3]&31)];
#endif
        for(Word j=0;j<Features;j++){
            Word key=(keys[j]+j*0x9e3779b9u)*0x85ebca6bu;
            Byte *r=rows[j]=table[key>>11];
            x[j]=odds[r[1]]-odds[r[0]];
            sum+=x[j]*(weights[0][j]+local[j]);
        }
        int z=(sum>>12)+Radius;
        int p=probability[z<0?0:z>2*Radius?2*Radius:z];
        Word mid=low+(((unsigned long)(high-low)*(65536-p))>>16);
#ifdef PACK_FIELDS
        int bit=(data[i/8]>>(7-i%8))&1;
#else
        int bit=code>mid;
        data[i/8]|=bit<<(7-i%8);
#endif
        if(bit)low=mid+1;else high=mid;
        while((low^high)<(1u<<24)){
#ifdef PACK_FIELDS
            putchar(low>>24);
#else
            code=code*256+*packet++;
#endif
            low<<=8;
            high=high*256+255;
        }
        for(int j=0;j<Features;j++){
            int d=((bit*65536-p)*x[j]+(1<<(Gain-1)))>>Gain;
            for(int* w:{weights[0],local}){
                int u=w[j]+d;
                w[j]=u< -32768?-32768:u>32768?32768:u;
            }
            Byte *r=rows[j];
            if(r[bit]<255)++r[bit];
            if(r[1-bit]>5)r[1-bit]=3+r[1-bit]/2;
        }
    }
#ifdef PACK_FIELDS
    for(int i=0;i<4;i++,low<<=8)putchar(low>>24);
#endif
}
}
