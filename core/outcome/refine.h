// Inputs are causal base-two log odds in units of 1/256.
// Configuration flags and fitted parameters are carried by the packet.
constexpr int SEARCH=1, RESIDUAL=2, GUIDE=4;
constexpr U REGION=8192;
inline int clipScore(int s){return clamp(s,-4096,4096);}
inline int gain(int s,int g){return clipScore(scaled(s*g,12));}
inline int oldScale(int s,int j){
    constexpr int scales[]={256,248,264,240,272,224,288};
    return clipScore(scaled(s*scales[j],8));
}
// Two stages. The first corrects runs of previous mistakes, and the second
// learns the errors that remained after that correction.
struct Errors {
    int w[2][32768]={},history[2]={},id[2],q[2],direction[2];
    int rate=4;
    int predict(int s,U pre,int k){
        for(int j=0;j<2;j++){
            int sign=direction[j]=s>=0?1:-1;
            int bucket=min(15,abs(s)>>7);
            id[j]=j ? ((pre<<7)|((history[j]&15)<<3)|(bucket>>1))
                    : ((k<<12)|((history[j]&255)<<4)|bucket);
            s=clipScore(s+sign*(w[j][id[j]]>>12));
            q[j]=prob[4096+s];
        }
        return s;
    }
    void learn(int bit){
        for(int j=0;j<2;j++){
            int sign=direction[j];
            int &v=w[j][id[j]];
            v=clamp(v+((sign*(bit*65536-q[j]))>>rate),-2097152,2097152);
            history[j]=((history[j]<<1)|(bit!=(q[j]>=32768)))&255;
        }
    }
};
// Region instructions control how quickly the second online mixer adapts.
// It learns a slope, bit-plane bias, and per-prefix bias from actual errors.
struct Guided {
    int slope=0,phase[8]={},prefix[256]={},x=0;
    int predict(int s,int k,int pre){
        x=clamp(s>>4,-96,96);
        return prob[4096+clipScore(s+((x*slope)>>16)+(phase[k]>>12)+(prefix[pre]>>12))];
    }
    void learn(int action,int k,int pre,int err){
        constexpr int shifts[]={0,7,5,3};
        if(!action)return;
        int shift=shifts[action];
        slope=clamp(slope+((x*err)>>(shift+7)),-524288,524288);
        phase[k]=clamp(phase[k]+(err>>shift),-2097152,2097152);
        prefix[pre]=clamp(prefix[pre]+(err>>(shift-2)),-2097152,2097152);
    }
};
struct Params {
    int flags=0,m=0,g=4096;
#ifdef MINARC_SWITCH_ELF
    B actions[(LENGTH+REGION-1)/REGION];
#else
    vector<B> scales,actions;
#endif
    int delta[4]={};
    int combine(int z,const int16_t *x)const{
        int d=0;for(int j=0;j<4;j++)d+=delta[j]*int(x[j]);
        return clipScore(z+scaled(d,12));
    }
#ifndef MINARC_SWITCH_ELF
    int apply(int s,U pos)const{
        return m&16?oldScale(s,scales[pos/32768]):s;
    }
    void write(ostream& f)const{
        f.put(m);f.put(flags);
        if(flags&SEARCH){f.put(g&255);f.put(g>>8);
            for(int v:delta){f.put(v&255);f.put((v>>8)&255);}
        }
        if(flags&RESIDUAL)f.put(4);
        Bits b;
        for(B a:scales)b.put(a,3);
        for(B a:actions)b.put(a,2);
        f.write((char*)b.v.data(),b.v.size());
    }
    void read(istream& f,U n){
        m=f.get();flags=f.get();
        if(m<0||m>31||flags<1||flags>7)throw runtime_error("bad mode");
        if(flags&SEARCH){g=f.get();g+=256*f.get();if(g<2048||g>6144)throw runtime_error("bad gain");
            for(int &v:delta){
                int lo=f.get(),hi=f.get();v=lo+256*hi;if(v>=32768)v-=65536;
                if(abs(v)>8192)throw runtime_error("bad multiplier");
            }
        }
        if((flags&RESIDUAL)&&f.get()!=4)throw runtime_error("bad residual rate");
        if(m&16)scales.resize((n+32767)/32768);
        if(flags&GUIDE)actions.resize((n+REGION-1)/REGION);
        Bits b;b.v.resize((scales.size()*3+actions.size()*2+7)/8);
        if(!f.read((char*)b.v.data(),b.v.size()))throw runtime_error("bad side data");
        for(B &a:scales){a=b.get(3);if(a>6)throw runtime_error("bad scale");}
        for(B &a:actions)a=b.get(2);
        if(b.get((8-b.pos%8)%8))throw runtime_error("bad padding");
    }
#endif
};
