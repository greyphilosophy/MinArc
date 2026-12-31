// First two bytes at every referenced entry in segments 2..14.
// No jump is followed; this only predicts bytes in the decoded file.
static inline unsigned word(const unsigned char *p){ return p[0]*256+p[1]; }
static inline int entry(const unsigned char *obj,unsigned off){
    if(off-39444>=245484-39444)return -1;
    unsigned s=39444;
    for(;;){
        if(off-s<8)return -1;
        unsigned length=word(obj+s+2)+4;
        if(off-s<length)break;
        s+=length;
    }
    unsigned a=25874+word(obj+s+4);
    unsigned count=word(obj+s+6);
    for(unsigned k=0;k<count;k++){
        unsigned x=off-s-8-word(obj+a+8*k);
        if(x<2)return x?0x56:0x4e;
    }
    return -1;
}
