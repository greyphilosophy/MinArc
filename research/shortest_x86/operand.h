// MSB first. Predictions only, including accidental opcode matches.
static inline unsigned adjust(const unsigned char* a,unsigned pos,unsigned i,unsigned p){
    if(pos-39454>=245484-39454)return p;
    unsigned x=pos&~1u, op=word(a+x-2), bit=i+8*(pos&1);
    unsigned guess=2;
#if MASK & 1
    // Find the nearest LINK A6 and use its local allocation as a scale.
    if(op==0x486e){
        unsigned j=x-2;
        while(j>39444 && word(a+j-4)!=0x4e56)j-=2;
        unsigned frame=(-word(a+j-2))&65535;
        if(frame && (32768u>>bit)>frame)guess=1;
        if(bit==15)guess=0;
    }
#endif
#if MASK & 2
    // Index into eight-byte jump slots with a two-byte bias.
    if(op==0x4ead && bit>=13)guess=bit==14;
#endif
#if MASK & 4
    // Normalize the most recent PC-relative reference to this PC.
    if(op==0x487a){
        unsigned j=x-2;
        while(j>39444 && word(a+j-2)!=op)j-=2;
        if(j>39444)guess=((word(a+j)+j-x)>>(15-bit))&1;
    }
#endif
#if MASK & 8
    // Word branches often skip a short block, landing on an even address.
    if((op&0xf0ff)==0x6000 && (bit<8 || bit==15))guess=0;
#endif
#if MASK & 16
    // Mix a previous operand from the same aligned instruction context.
    if(guess==2){
        for(unsigned j=x-4;j>x-260;j-=2)
            if(word(a+j-2)==op){guess=(word(a+j)>>(15-bit))&1;break;}
    }
#endif
    if(guess>1)return p;
    unsigned weight=STRENGTH;
    return guess ? p+((32767-p)>>weight) : p-(p>>weight);
}
