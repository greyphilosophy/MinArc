// Second level on top of Expert, shared by the recoder and freestanding ELF.
// Mask 1 = news markers and duplicate resource header, 2 = word contexts, 4 = object lanes,
// 8 = adaptive step, 16 = a separate local mixer per file and bit position.
struct Fusion {
    using U=unsigned;
    using Byte=unsigned char;
    struct Count { Byte n[2]; };
    struct Weight { float w, squares; };
    static Count counts[1<<22];
    static Weight banks[100][5];
    U file=255, pos=0, bit=0, prefix=1, word=0, last=0, history=0, map=0;
    Byte header[16]={};
    Count *active[3];
    Weight *rows[2];
    float x[5], prob;
    bool enabled;
    int implied=-1;

    // At this point only the prefix of the current byte is known.
    U forecast(U p,U group) {
        if(group!=file) {
            file=group;
            pos=word=last=history=0;
        }
#if FUSION & 1
        // obj2 starts with a control byte. Its raw resource header starts
        // at position 1 and carries a big-endian offset to an identical copy.
        if(file==11 && map>=256 && pos-1-map<16)
            implied=(header[pos-1-map]>>(7-bit))&1;
        else {
            // Dictionary token for rnews after "#! " and its escape byte.
            // Retain the escape to distinguish the two shell shebangs.
            int known=-1;
            if(file==4) {
                if(history==0x232120f0u) known=0xbf;
                if(history==0x2120f0bfu) known=32;
                if(history==0x20f0bf20u && bit<4) known=48;
            }
            implied=known<0?-1:((known>>(7-bit))&1);
        }
#endif
        enabled=(file<10 ? FUSION&2 : FUSION&4);
        if(!enabled) return p;
        U stride=file==10?2:4;
        U lane=(pos-1)%stride;
        U up=(history>>(8*(stride-1)))&255;
        U keys[3];
        if(file<10) {
            keys[0]=word;
            keys[1]=word*65537+last;
            keys[2]=(history&65535)*257+last;
        } else {
            keys[0]=up+lane*256;
            keys[1]=up*256+(history&255);
            keys[2]=(history&65535)*4+lane;
        }
        float base=Expert::stretchOdds(p);
        x[0]=base; x[1]=1;
        for(U j=0;j<3;j++) {
            U k=keys[j]*521+prefix+0x9e3779b9u*(j+3*(file>=10));
            k=(k^(k>>16))*0x7feb352du;
            auto a=active[j]=counts+(k>>10);
            U n=a->n[0]+a->n[1];
            // Unseen contexts abstain.
            x[2+j]=n?Expert::stretchOdds((2*a->n[1]+1)*2048/(n+1)):0;
        }
        rows[0]=banks[file<10?0:file-9];
        rows[1]=banks[3+8*file+bit];
        float z=0;
        for(int j=0;j<1+!!(FUSION&16);j++)
            for(int i=0;i<5;i++) z+=rows[j][i].w*x[i];
        z=z>6?6:z< -6?-6:z;
        Expert::Bits gain;
        gain.i=0x3f800000+int(z*8388608);
        float a=(2*p+1)*gain.f;
        prob=a/(a+(8191-2*p));
        U v=U(prob*4096);
        return v>4095?4095:v;
    }

    void learn(U y) {
        if(enabled) {
            for(int j=0;j<1+!!(FUSION&16);j++)
                for(int i=0;i<5;i++) {
                    Weight &a=rows[j][i];
                    float g=(float(y)-prob)*x[i];
                    float step=1.f/65536;
#if FUSION & 8
                    a.squares+=g*g;
                    float scale;
                    asm("sqrtss %1,%0":"=x"(scale):"x"(1.f+a.squares));
                    step+=.01f/scale;
#endif
                    a.w+=step*g;
                }
            for(auto a:active) {
                if(a->n[y]==255) { a->n[0]>>=1; a->n[1]>>=1; }
                ++a->n[y];
            }
        }
        prefix=prefix*2+y;
        if(++bit==8) {
            U b=prefix&255;
#if FUSION & 1
            if(file==11 && pos-1<16) {
                header[pos-1]=b;
                if(pos>=5 && pos<=8) map=map*256+b;
            }
#endif
            history=history*256+b;
            // Undo the text teacher's reversible punctuation swap.
            if(file<10 && ((b-43)&235)==0) b^=16;
            U ch=b|32;
            if(ch>='a' && ch<='z') word=word*31+ch;
            else if(word) { last=word; word=0; }
            ++pos; prefix=1; bit=0;
        }
    }
};
Fusion::Count Fusion::counts[1<<22];
Fusion::Weight Fusion::banks[100][5];
