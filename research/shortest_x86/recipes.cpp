// Same causal predictor and range update in the host encoder and Linux reader.
// Each frame resets all model state. Bits 0..1 select the inverse transform,
// 2..3 the topology, 4 word prefixes, 5 adaptive rates, 6 a second mixer.
// Bit 7 restores the repeated resource header from the stored map offset.
#ifdef HOST
#include <cstdio>
#include <cstdlib>
#endif
using B = unsigned char;
using U = unsigned;
using Wide = unsigned long long;
constexpr U limit = 1 << 20;
static B data[limit];
struct Count { B n[2], epoch; };
static Count table[1<<23];
struct Weight {
    int w;
    U squares;
    void learn(int x, int error, bool adaptive) {
        int g = x * error / 256;
        int rate = 8;
        if (adaptive) {
            // Integer power-of-two approximation to 1/sqrt(1+sum(g^2)).
            U d = U(g*g) >> 12;
            if (squares + d >= squares) squares += d;
            rate += 256 >> ((31-__builtin_clz(squares|1))/2);
        }
        w += g * rate / 4096;
        if (w > 4096) w = 4096;
        if (w < -4096) w = -4096;
    }
};
static Weight bank[65][16];
static int squash(int z) {
    // z is measured in 1/64 log-odds units. Complement by symmetry.
    U a = z < 0 ? -z : z;
    U p = 2048 >> (a/48 > 10 ? 10 : a/48);
    p -= p*(a%48)/96;
    return z < 0 ? p : 4096-p;
}
static U hash32(U x) {
    x ^= x>>16; x *= 0x7feb352dU; x ^= x>>15;
    return x;
}
#ifndef HOST
extern "C" const B packet[],packet_end[];
[[noreturn]] static void finish(long status);
static B readByte(const B *&p) {
    if(p==packet_end) finish(4);
    return *p++;
}
#endif
static const B *run(U recipe, U n, U epoch, const B *in) {
    for (auto &row:bank)
        for (auto &w:row) w = {0,0};
    U lo=0, hi=~0u, word=0, prior=0;
#ifndef HOST
    U code=0;
    for(int j=0;j<4;j++) code=code*256+readByte(in);
#endif
    for(U i=0;i<n;i++) {
        U keys[14], m=0, h=0;
        for(U k=0;k<=12;k++) {
            if(k<=4 || k==6 || k==8 || k==12) keys[m++]=h;
            if(k<i) h=h*257+data[i-k-1]+1;
        }
        U left=i?data[i-1]:0;
        if(recipe&16) {
            keys[m++]=word;
            keys[m++]=word*65537+prior;
        }
        U mode=(recipe>>2)&3;
        if(mode) {
            U stride=mode==1?2:mode==2?4:216;
            U up=i>=stride?data[i-stride]:0;
            U ul=i>stride?data[i-stride-1]:0;
            U up2=i>=2*stride?data[i-2*stride]:0;
            keys[m++]=up+256*(i%stride);
            keys[m++]=up+256*up2;
            keys[m++]=left+256*up+65536*ul;
            keys[m++]=mode==3 ? ((left&31)<<10)+((up>>2)<<4)+(ul&15)
                               : ((left+up-ul)&255)+256*(i%stride);
        }
        U prefix=1;
        for(int j=7;j>=0;j--) {
            Count *cells[14];
            int x[16], score=0;
            Weight *local=bank[1+(left>>5)*8+j];
            for(U t=0;t<m;t++) {
                U slot=hash32(keys[t]*521+prefix+t*0x9e3779b9u)&((1<<23)-1);
                auto &c=table[slot];
                if(c.epoch!=epoch) c={{0,0},B(epoch)};
                cells[t]=&c;
                int a=2*c.n[0]+1,b=2*c.n[1]+1;
                x[t]=44*(__builtin_clz(U(a))-__builtin_clz(U(b)));
                score+=x[t]*(32+bank[0][t].w);
            }
            int z=score/256;
            if(recipe&64) {
                x[m]=z>512?512:z< -512?-512:z;
                x[m+1]=64;
                int correction=0;
                for(U t=0;t<m+2;t++) correction+=x[t]*local[t].w;
                z+=correction/256;
            }
            U p=squash(z);
            U mid=lo+U((Wide(hi-lo)*p)>>12);
#ifdef HOST
            U bit=(data[i]>>j)&1;
#else
            U bit=code<=mid;
#endif
            if(bit) hi=mid;
            else lo=mid+1;
            while((lo^hi)<(1u<<24)) {
#ifdef HOST
                putchar(lo>>24);
#else
                code=code*256+readByte(in);
#endif
                lo<<=8; hi=(hi<<8)|255;
            }
            int error=int(bit)*4096-int(p);
            for(U t=0;t<m;t++) {
                auto &c=*cells[t];
                if(c.n[bit]==255) { c.n[0]>>=1; c.n[1]>>=1; }
                ++c.n[bit];
                bank[0][t].learn(x[t],error,recipe&32);
            }
            if(recipe&64)
                for(U t=0;t<m+2;t++) local[t].learn(x[t],error,recipe&32);
            prefix=2*prefix+bit;
        }
        data[i]=B(prefix);
        U ch=data[i]|32;
        if(ch>='a' && ch<='z') word=word*31+ch;
        else if(word) { prior=word; word=0; }
    }
#ifdef HOST
    for(int j=3;j>=0;j--) putchar((lo>>(8*j))&255);
#endif
    return in;
}

#ifdef HOST
int main(int argc,char **argv) {
    if(argc!=2) return 2;
    U n=fread(data,1,limit,stdin);
    if(getchar()!=EOF || ferror(stdin)) return 2;
    run(atoi(argv[1]),n,1,nullptr);
    return ferror(stdout)!=0;
}
#else
static B output[limit];
[[noreturn]] static void finish(long status) {
    asm volatile("syscall"::"a"(60L),"D"(status):"rcx","r11","memory");
    __builtin_unreachable();
}
static void emit(const B *p,U n) {
    while(n) {
        long z;
        asm volatile("syscall":"=a"(z):"a"(1L),"D"(1L),"S"(p),"d"(long(n)):"rcx","r11","memory");
        if(z==-4) continue;
        if(z<=0) finish(2);
        p+=z; n-=z;
    }
}
static void inverse(U recipe,U n) {
    U action=recipe&3;
    if(action==1) {
        // NUL starts an article. The length is implicit in the next boundary.
        U i=0;
        while(i<n) {
            if(data[i++]) finish(3);
            U end=i;
            while(end<n && data[end]) ++end;
            U len=end-i;
            B digits[10]; U k=10;
            digits[--k]='\n';
            do { digits[--k]='0'+len%10; len/=10; } while(len);
            emit((const B*)"#! rnews ",9);
            emit(digits+k,10-k);
            emit(data+i,end-i); i=end;
        }
        return;
    }
    const B *body=data;
    if(action) {
        U width=action==2?2:4;
        U count=n/width;
        for(U i=0;i<n;i++)
            output[i]=i<count*width?data[(i%width)*count+i/width]:data[i];
        body=output;
    }
    if(recipe&128) {
        if(n<244) finish(6);
        U map=0;
        for(U j=0;j<4;j++) map=map*256+body[j];
        if(map<256 || map>n+12) finish(6);
        U fields[]={256,map,map-256,n+28-map};
        B header[16];
        for(U j=0;j<16;j++) header[j]=fields[j/4]>>(24-8*(j%4));
        emit(header,16);
        emit(body+4,map-16);
        emit(header,16);
        emit(body+map-12,n+12-map);
    } else emit(body,n);
}
extern "C" __attribute__((force_align_arg_pointer,noreturn)) void start() {
    const B *p=packet;
    for(U epoch=1;p!=packet_end;epoch++) {
        if(epoch>255 || Wide(packet_end)-Wide(p)<8) finish(4);
        U recipe=p[0], n=p[1]+256*p[2]+65536*p[3];
        if(n>limit) finish(5);
        p=run(recipe,n,epoch,p+4);
        inverse(recipe,n);
    }
    finish(0);
}
#endif
