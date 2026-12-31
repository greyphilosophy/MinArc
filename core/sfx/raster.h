// A separate binary arithmetic stream for highly correlated packed rows.
// All context bits precede the current bit. Missing neighbors are zero.
namespace raster {
using Byte=unsigned char;
using Word=unsigned;
static Byte table[1<<21][2];
#ifdef RASTER_RATE
constexpr int Radius=3840, Banks=1025, Gain=RASTER_RATE;
#elif defined(MINARC_WIDE_RASTER)
constexpr int Radius=3840, Banks=1025, Gain=13;
#else
constexpr int Radius=2048, Banks=34, Gain=14;
#endif
#if RASTER_MODE == 2
constexpr int Features=28;
#elif defined(MINARC_MULTISCALE)
constexpr int Features=20;
#else
constexpr int Features=12;
#endif
#if defined(PATCH_ROWS) || defined(IMAGE_PATCH)
static int weights[Banks][Features+2];
#else
static int weights[Banks][Features];
#endif
static int odds[256],probability[2*Radius+1];

#if RASTER_DIRECTION
// Reverse rows and/or reverse pixel order within rows. The two operations
// commute, so the same loop in the encoder and reader is sufficient.
static void orient(Byte *data, Word n, Word width){
#if RASTER_DIRECTION & 1
    for(Word i=0;i<n/2;i++){
        Word j=n-width-(i/width)*width+i%width;
        Byte b=data[j];data[j]=data[i];data[i]=b;
    }
#endif
#if RASTER_DIRECTION & 2
    auto reverse=[](Byte b){
        b=(b>>4)|(b<<4);
        b=(b&0xcc)>>2|(b&0x33)<<2;
        return Byte((b&0xaa)>>1|(b&0x55)<<1);
    };
    for(Word i=0;i<n;i+=width)for(Word j=0;j<width/2;j++){
        Byte *a=data+i+j,*z=data+i+width-1-j;
        Byte b=reverse(*a);*a=reverse(*z);*z=b;
    }
#endif
}
#endif

#ifdef JOINT_PAGE
static void run(Byte *data,Word n,Word width,const Byte *packet,const Byte *end,vector<Byte> &stream
#ifdef IMAGE_PATCH
                ,bool usePatch=false
#endif
                ){
#ifdef IMAGE_PATCH
    image::Dictionary dictionary(usePatch);
#endif
    memset(table,0,sizeof(table));
    memset(weights,0,sizeof(weights));
    auto take=[&](){require(packet!=end);return *packet++;};
#else
static void run(Byte *data,Word n,Word width,const Byte *packet){
#endif
#if RASTER_DIRECTION && defined(PACK_FIELDS)
    orient(data,n,width);
#endif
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
#ifdef JOINT_PAGE
    for(int k=0;k<4;k++)code=code*256+take();
#else
    for(int k=0;k<4;k++)code=code*256+*packet++;
#endif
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
        Word keys[Features]={left,up,two, (left&7)+(a&31)*8,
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
#if RASTER_MODE == 2
        Word five=window(5*stride-8),six=window(6*stride-8);
        Word c=three>>6,d=four>>6;
        keys[20]=five;
        keys[21]=six;
#ifdef FUSION_SPATIAL
        // Combine patches with the aligned left, upper and upper-left
        // bytes on the oriented page. Every bit is already decoded.
        keys[22]=(left&255)|((up>>8)<<8)|((window(stride)>>8)<<16);
#else
        keys[22]=window(8*stride-8);
#endif
        keys[23]=window(12*stride-8);
        keys[24]=(a&31)|((b&31)<<5)|((c&31)<<10)|((d&31)<<15);
        keys[25]=up^(two<<1)^(three<<2)^(four<<3);
        keys[26]=left*65536u+two;
        keys[27]=(a&7)|((b&7)<<3)|((c&7)<<6)|((d&7)<<9)|(((five>>6)&7)<<12)|(((six>>6)&7)<<15);
#endif
        Byte *rows[Features];
#if defined(PATCH_ROWS) || defined(IMAGE_PATCH)
        int x[Features+2],sum=0;
#else
        int x[Features],sum=0;
#endif
#if RASTER_MODE
        int *local=weights[1+(keys[8]&255)+256*((left>>2)&3)];
#elif defined(MINARC_WIDE_RASTER)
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
#if defined(PATCH_ROWS) || defined(IMAGE_PATCH)
#ifdef IMAGE_PATCH
        bool active=dictionary.predict(window,stride,left,up,two,x[Features],x[Features+1]);
#else
        bool active=patch::predict(window,stride,left,up,two,x[Features],x[Features+1]);
#endif
        for(int j=Features;j<Features+2;j++)
            sum+=x[j]*(weights[0][j]+local[j]);
#endif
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
#ifdef JOINT_PAGE
            stream.push_back(low>>24);
#else
            putchar(low>>24);
#endif
#else
#ifdef JOINT_PAGE
            code=code*256+take();
#else
            code=code*256+*packet++;
#endif
#endif
            low<<=8;
            high=high*256+255;
        }
#if defined(PATCH_ROWS) || defined(IMAGE_PATCH)
#ifdef IMAGE_PATCH
        if(active)dictionary.learn(bit);
#else
        if(active)patch::learn(bit);
#endif
        for(int j=0;j<Features+2;j++){
#else
        for(int j=0;j<Features;j++){
#endif
            int d=((bit*65536-p)*x[j]+(1<<(Gain-1)))>>Gain;
            for(int* w:{weights[0],local}){
                int u=w[j]+d;
                w[j]=u< -32768?-32768:u>32768?32768:u;
            }
#if defined(PATCH_ROWS) || defined(IMAGE_PATCH)
            if(j>=Features)continue;
#endif
            Byte *r=rows[j];
            if(r[bit]<255)++r[bit];
            if(r[1-bit]>5)r[1-bit]=3+r[1-bit]/2;
        }
    }
#ifdef PACK_FIELDS
#ifdef JOINT_PAGE
    for(int i=0;i<4;i++,low<<=8)stream.push_back(low>>24);
#else
    for(int i=0;i<4;i++,low<<=8)putchar(low>>24);
#endif
#elif RASTER_DIRECTION
    orient(data,n,width);
#ifdef JOINT_PAGE
    require(packet==end);
#endif
#endif
}
}
