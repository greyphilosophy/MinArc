// A single previous-operand lookup for fixed and moving address bases.
static inline unsigned adjust(const unsigned char *a,unsigned pos,unsigned i,unsigned p){
    if(pos-39454>=245484-39454)return p;
    unsigned x=pos&~1u, op=word(a+x-2);
    bool moving=op==0x487a || (op&0xf0ff)==0x6000;
    if(!moving && op!=0x486e && op!=0x4ead)return p;
    unsigned j=x-4;
    while(j>39444 && word(a+j-2)!=op)j-=2;
    if(j<=39444)return p;
    unsigned target=word(a+j)+(moving?j-x:0);
    unsigned g=(target>>(15-i-8*(pos&1)))&1;
#if MASK == 1
    unsigned d=(p*(32767-p))>>(15+STRENGTH);
#else
    unsigned d=(g?32767-p:p)>>STRENGTH;
#endif
    return g?p+d:p-d;
}
