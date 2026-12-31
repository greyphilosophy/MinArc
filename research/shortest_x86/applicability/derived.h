// Little endian bit stream. Each block ends on a byte boundary.
static __attribute__((used)) void derived(void) {
    size left, n;
    __builtin_memcpy(&left,packet,8);
    require(left>=8);
    __builtin_memcpy(&n,packet+8,8);
    const byte *p=packet+16;
    left-=8;
    byte out[32768];
    while(n){
        unsigned len=n>32768?32768:n;
        require(left>=3);
        const byte *plan=p;
        unsigned k=p[2],bits=0,have=0;
        require(k<=8);
        p+=3;
        left-=3;
        for(unsigned i=0;i<len;i++){
            while(have<(k==8?8:1)){
                require(left);
                bits|=(unsigned)*p++<<have;
                --left;
                have+=8;
            }
            unsigned width=8;
            if(k<8){
                if(!(bits&1)) width=k;
                bits>>=1;
                --have;
            }
            if(have<width){
                require(left);
                bits|=(unsigned)*p++<<have;
                --left;
                have+=8;
            }
            unsigned x=bits&((1u<<width)-1);
            out[i]=(x>>1)^-(x&1);
            bits>>=width;
            have-=width;
        }
        for(unsigned j=2;j;--j){
            unsigned w=plan[j-1];
            if(w) for(unsigned i=w;i<len;i++) out[i]+=out[i-w];
        }
        send(out,len);
        n-=len;
    }
    require(!left);
    finish(0);
}
__asm__(".globl start\nstart: call derived\n");
