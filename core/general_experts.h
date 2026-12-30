#pragma once
// OCX1. The OCM1 teacher always learns from the real bit and its own q.
// All additional contexts are computed from the already decoded prefix.
struct Experts {
    static constexpr int D=16;
    struct Row { int w[D]{}; };
    Row bank[2048]{};
    vector<Cell> memory=vector<Cell>(1<<22);
    vector<U> last=vector<U>(1<<18);
    int votes[4097]{};
    U stride=1, recent=0, misses=0, offset=0, key[9]{}, above=0, left=0;
    bool ready=false;
    void start(const B *p,U i,U h,U word,U prev,U classes) {
        // Vote for a period from recurring, non-flat three-byte patches.
        offset=i-pad;
        if((offset&4095)==0){
            for(auto &v:votes)v/=2;
        }
        U &at=last[hash32(h&0xffffff)&(last.size()-1)];
        if(at && i-at<=4096 && i-at>=3 && p[-1]!=p[-2]){
            U gap=i-at;
            if(++votes[gap]>votes[stride])stride=gap;
        }
        at=i;
        ready=votes[stride]>=4 && offset>=2*stride+1;
        above=ready?p[-int(stride)]:0;
        U nw=ready?p[-int(stride)-1]:0;
        U ne=ready?p[1-int(stride)]:0;
        U up2=ready?p[-2*int(stride)]:0;
        left=p[-1];
        U keys[]={above,above+256*left,above+256*nw+65536*ne,
                  above+256*up2+65536*left,(above+left-nw)&255,
                  U(p[-2])+256u*p[-4]+65536u*p[-6],
                  (h&0xe0e0e0e0u)^(classes<<2),word*257+prev+left,
                  h*257u+p[-5]+65537u*p[-9]};
        for(int j=0;j<9;j++)key[j]=hash32(keys[j]+U(j)*0x9e3779b9u);
    }
    Cell *cells[9];
    Row *rows[5];
    int x[D];
    int forecast(int base,int q,const int *teacher,U pre,int depth,int k,bool active) {
        int z=clamp(base,-4096,4096);
        U confidence=U(abs(z))>>8;
        rows[0]=bank+k;
        rows[1]=bank+8+pre;
        rows[2]=bank+264+(misses&63)+64*depth;
        rows[3]=bank+776+(recent&255);
        rows[4]=bank+1032+confidence+17*(active+2*ready+4*(left>>5));
        // Byte suffix backoff. Interpolate from short to long contexts
        // only when the active prefix has support at that order.
        int back=0;
        for(int j=0;j<8;j++)if(teacher[j])back=(back+3*teacher[j])/4;
        x[0]=back-(z>>4);
        x[1]=z>>4;
        x[2]=teacher[23];
        x[3]=q>=32768?16:-16;
        x[4]=16;
        x[5]=ready?((above>>(7-k)&1)?32:-32):0;
        U bits=(left<<k)|(pre-(1u<<k));
        U north=(above<<k);
        for(int j=0;j<9;j++){
            U id=key[j]+pre*0x85ebca6bu;
            if(j==2 && ready)id=hash32((bits&255)+256*(north&65535)+0xb0040000u);
            Cell &c=memory[id>>10];
            if(c.tag!=uint16_t(id))c={uint16_t(id),{0,0}};
            cells[j]=&c;
            x[6+j]=(j<5&&!ready)?0:logs[c.count[1]]-logs[c.count[0]];
        }
        x[15]=teacher[depth]-back;
        int sum=0;
        for(auto r:rows)for(int j=0;j<D;j++)sum+=r->w[j]*x[j];
        return prob[4096+clamp(z+(sum>>12),-4096,4096)];
    }
    void update(int y,int q,int teacher){
        int error=y*65536-q;
        for(int j=0;j<D;j++){
            int step=(error*x[j]+32768)>>16;
            for(auto r:rows)r->w[j]=clamp(r->w[j]+step,-16384,16384);
        }
        for(auto c:cells)c->update(y);
        recent=2*recent+y;
        misses=2*misses+(y!=(teacher>=32768));
    }
};
