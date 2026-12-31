// Trusted encoder output, externally delimited V1 programs. One block per frame.
static __attribute__((used)) void primitive(void) {
    size left;
    __builtin_memcpy(&left, packet, 8);
    const byte *p = packet+8;
    byte x[4096];
    while (left) {
        require(left >= 2);
        unsigned len = p[0]+256u*p[1];
        left -= 2;
        p += 2;
        require(len && len <= left);
        left -= len;
        const byte *end = p+len;
        unsigned copies=0, n=0, op=0;
        while (end-p >= 2 && p[0]==4 && p[1]==3) {
            ++copies;
            p += 2;
        }
        if (p<end && *p>=7) op=*p++;
        while (p<end) {
            unsigned tag=*p++;
            if (!tag) {
                require(end-p <= 4096-n);
                while (p<end) x[n++]=*p++;
            } else {
                require(tag<=2 && end-p>=tag);
                unsigned count=tag==2 ? *p++ : 1;
                byte b=*p++;
                require(count<=4096-n);
                while (count--) x[n++]=b;
            }
        }
        require(n);
        if (op==7) {
            for (unsigned i=0;i<n/2;i++) {
                byte t=x[i]; x[i]=x[n-1-i]; x[n-1-i]=t;
            }
        } else if (op==10) {
            byte t=x[0];
            for (unsigned i=1;i<n;i++) x[i-1]=x[i];
            x[n-1]=t;
        } else if (op) {
            require(op==8 || op==9 || op==11 || op==15);
            byte prev=0;
            for (unsigned i=0;i<n;i++) {
                byte v=x[i];
                x[i]=op==8 ? v-prev : op==9 ? v+prev :
                     op==11 ? v^(v>>1) : v^prev;
                prev=op==8 ? v : x[i];
            }
        }
        while (copies) {
            require(n<=2048);
            for (unsigned i=0;i<n;i++) x[n+i]=x[i];
            n*=2;
            --copies;
        }
        send(x,n);
    }
    finish(0);
}
__asm__(".globl start\nstart: call primitive\n");
