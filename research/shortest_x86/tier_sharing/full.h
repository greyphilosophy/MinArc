// Included in the freestanding positional reader. Only trusted, pinned builds.
// Packet order: GEO, shared tier packet, residual, line breaks, raster.
namespace tier {
using I = unsigned;
struct Stream {
    const B *p;
    I lo, hi, x;
    void init(const B *src) {
        p=src; lo=x=0; hi=~0u;
        for(int j=0;j<4;j++) x=x*256+*p++;
    }
    I bit(I prob) {
        I mid=lo+((Z(hi-lo)*(4096-prob))>>12);
        I y=x>mid;
        if(y) lo=mid+1; else hi=mid;
        while((lo>>24)==(hi>>24)) {
            x=x*256+*p++;
            lo<<=8;
            hi=(hi<<8)|255;
        }
        return y;
    }
};
static Stream offsets[3], rest;
static const B *tags;
static I tagpos, previous[3], mode;
static signed char weights[3][16][512], recall[3][851968];
static I tag() {
    I i=tagpos++;
    return (tags[i/8]>>(7-i%8))&1;
}
static void adjust(signed char &v,int d) {
    if(v*d<7) v+=d;
}
static I rank() {
    I t=tag()?1+tag():0;
    I prev=previous[t], prefix=1, bits=t==0?7:t==1?10:15;
    auto mem=recall[mode==3 && t==2 ? 1 : t];
    for(int j=int(bits)-1;j>=0;j--) {
        I h=prefix*2654435761u;
        I keys[]={0,1+(prev&7),9+((h>>24)&15),
                  25+((h^(prev*2246822519u))%487),25+((h>>8)%487)};
        auto z=weights[t][j];
        auto &mref=mem[(h^(prev*3266489917u))%851968];
        int score=mref;
        for(I u:keys) score+=z[u];
        I prob=2048+2040*score/(__builtin_abs(score)+64);
        I y=offsets[t].bit(prob);
        if(y?prob<3584:prob>512) {
            int d=y?1:-1;
            for(I u:keys) adjust(z[u],d);
            adjust(mref,d);
        }
        prefix=2*prefix+y;
    }
    previous[t]=prefix-(1u<<bits);
    return previous[t]+(t==0?0:t==1?128:1152);
}
static I get32(const B *p) {
    I v; __builtin_memcpy(&v,p,4); return v;
}
static void init(const B *p) {
    mode=p[4];
    tags=p+20;
    const B *src=tags+62845;
    for(int i=0;i<3;i++) {
        offsets[i].init(src);
        src+=get32(p+8+4*i);
    }
    rest.init(src);
}
static I history, counts[256][256][2];
static I literal() {
    I v=1;
    while(v<256) {
        auto c=counts[history][v];
        I y=rest.bit(1+4094*(c[1]+1)/(c[0]+c[1]+2));
        c[y]++;
        v=2*v+y;
    }
    return history=v-256;
}
struct Word { B bytes[24]; I size; };
static Word words[22264], *order[22264], *active;
static I used, at;
static I next() {
    if(!active || at==active->size) {
        I c=literal();
        if(c!=255) return c;
        I size=literal();
        if(!size) return 255;
        I i;
        if(size==255) {
            i=rank();
            if(i>=used) exit(31);
            active=order[i];
        } else {
            if(size>24 || used>=22264) exit(32);
            i=used++;
            active=words+i;
            active->size=size;
            for(I j=0;j<size;j++) active->bytes[j]=literal();
        }
        while(i) { order[i]=order[i-1]; --i; }
        order[0]=active;
        at=0;
    }
    return active->bytes[at++];
}
}
class Der {
public:
    Der() {
        tier::init(packet+42581);
        for(int j=0;j<5;j++) k=k*256+bb[sp++];
    }
    int dec() {
        unsigned c=tier::next();
        if(tf && ((c-43)&235)==0) c^=16;
        return c;
    }
};
