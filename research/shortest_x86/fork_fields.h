// Calgary obj2 has 96 records stored contiguously from offset 256.
// Return -1 if the original arithmetic coder must supply the byte.
static inline int field(const unsigned char *obj,unsigned i){
    if(i>=1152 || i%12>=3)return -1;
    unsigned rank=i/12;
    if(rank-27<40)
        rank=rank<47 ? rank*2-27 : rank*2-66;
    unsigned offset=0;
    while(rank--){
        const unsigned char *p=obj+256+offset;
        offset+=4+(p[1]*256+p[2])*256+p[3];
    }
    return (offset>>(16-8*(i%12)))&255;
}
