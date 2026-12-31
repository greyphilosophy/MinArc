// Compare absolute offsets using a countdown from the last entry.
static inline unsigned word(const unsigned char *p){
    unsigned short n; __builtin_memcpy(&n,p,2);return __builtin_bswap16(n);
}
static inline int entry(const unsigned char *obj,unsigned off){
    if(off-39444>=245484-39444)return -1;
    const unsigned char *p=obj+39444;
    unsigned d=off-39444;
    while(d>=8){
        unsigned n=word(p+2)+4;
        if(d<n){
            auto base=obj+25874+word(p+4);
            for(unsigned k=word(p+6);k;--k)
                if(word(base+8*k-8)==((d-8)&~1u))
                    return (d&1)?0x56:0x4e;
            break;
        }
        p+=n;d-=n;
    }
    return -1;
}
