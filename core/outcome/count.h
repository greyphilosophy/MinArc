// Seven groups of eight features. Two permanent groups reproduce OC4H mode 2.
struct Count {
    Radix radix; U evidence;
    struct Pair {
        U tag,at[2];int loss[2],previous[2],score[2],error,run;
        int mass[2];
        U lo[2],hi[2],seen[2],last[2][4];
    };
#ifdef MINARC_SWITCH_ELF
    Pair tab[1<<22];
#else
    vector<Pair> tab=vector<Pair>(1<<22);
#endif
    Pair* row[8];U key[8],word=0,prev=0;
    int x[81]={};
    struct Rate {U n[2];};
    Rate rates[8][256][32]={}; Rate* sample[8][2];U now;const B *here;
    static int lg(U x){return 31-__builtin_clz(x|1u);}
    void start(const B* p,U pos){
        now=pos+1;here=p;
        U a=p[-1],b=p[-2],c=p[-3],d=p[-4],u=a|32;
        if(u>=97&&u<=122)word=word*263+u;
        else if(word){prev=word;word=0;}
        U h=a+256*b+65536*c;
        U v[]={a,a+256*b,h,h+(d<<24),word,word*257+prev,a+256*c,a+256*d};
        for(int i=0;i<8;i++)key[i]=hash32(v[i]+U(i)*2654435769u);
        if(options&2)radix.start(key[1]);
    }
    int similarity(U at,int old,int z)const{
        if(!at)return 0;
        const B* past=here-(now-at);
        int value=0;
        for(int j=1;j<=12;j++){
            int a=here[-j],b=past[-j];
            value+=(a==b)+(a>>5==b>>5);
        }
        return value-min(12,abs(z-old)>>7);
    }
    static int decay(int mass,U age){
        return int((mass*1024u)/(1024u+age));
    }
    void prepare(int pre,int z){
        evidence=0;
        for(int i=0;i<8;i++){
            U id=key[i]+U(pre)*0x9e3779b9u;
            Pair &p=tab[id>>10];row[i]=&p;
            if(p.tag!=id){p={};p.tag=id;}
            evidence=max(evidence,p.seen[0]+p.seen[1]);
            int a=p.at[0]?min(20,lg(now-p.at[0])):22;
            int b=p.at[1]?min(20,lg(now-p.at[1])):22;
            x[i]=a-b;
            x[i+8]=p.loss[1]-p.loss[0];
            x[i+16]=clamp(scaled(p.error,14),-24,24);
            x[i+24]=p.run;
            x[i+32]=3*(lg(16+decay(p.mass[1],now-p.at[1]))-lg(16+decay(p.mass[0],now-p.at[0])));
            x[i+40]=p.at[1]&&p.at[0]?similarity(p.at[1],p.score[1],z)-similarity(p.at[0],p.score[0],z):0;
            x[i+56]=x[i+64]=x[i+72]=0;
            for(int bit=0;bit<2;bit++){
                int dir=2*bit-1;
                U age=now-p.at[bit];
                sample[i][bit]=nullptr;
                if(!p.at[bit])continue;
                if(p.seen[bit]>=2){
                    U lo=p.lo[bit],hi=p.hi[bit];
                    int strength=p.seen[bit]>=5?12:6;
                    x[i+56]+=dir*(age<lo?-strength:age==lo?strength:0);
                    x[i+64]+=dir*(age==hi?strength:age>hi?-strength/2:0);
                }
                int bkt=age<16?int(age):min(31,12+lg(age));
                if(options&8){
                    // More subdivisions for well sampled, regular recurrences.
                    U spread=p.hi[bit]-p.lo[bit];
                    int bits=p.seen[bit]<8?0:p.seen[bit]<64?1:spread<=p.lo[bit]?3:2;
                    if(age>=16){
                        int k=lg(age);
                        bkt=16+(k-4)*8+((age>>(k-bits))&((1<<bits)-1))*(8>>bits);
                    }
                }
                int confidence=clamp(16+((dir*z)>>7),0,31);
                auto &r=rates[i][bkt][confidence];
                sample[i][bit]=&r;
                int total=r.n[0]+r.n[1];
                if(total>=32){
                    int delta=(int(r.n[1])*65536LL-total*1LL*prob[4096+dir*z])/(total+64);
                    x[i+72]+=dir*(delta/1024);
                }
            }
            x[i+48]=(p.loss[1]-p.previous[1])-(p.loss[0]-p.previous[0]);
        }
    }
    void update(int bit,int base,int z){
        int loss=2*(16-lg(bit?base:65536-base));
        for(auto &pair:sample)for(int b=0;b<2;b++)if(auto r=pair[b]){
            U total=r->n[0]+r->n[1],minor=min(r->n[0],r->n[1]);
            U limit=4096;
            if(options&4)limit=minor*64<total?262144:minor*8<total?32768:4096;
            if(total>=limit){r->n[0]>>=1;r->n[1]>>=1;}
            r->n[b==bit]++;
        }
        for(auto p:row){
            if(p->at[bit]){
                U gap=now-p->at[bit];
                U *v=p->last[bit];
                for(int j=3;j>0;j--)v[j]=v[j-1];
                v[0]=gap;
                U count=min(4u,++p->seen[bit]);
                p->lo[bit]=*min_element(v,v+count);
                p->hi[bit]=*max_element(v,v+count);
            }
            p->error+=bit*65536-base-scaled(p->error,5);
            p->run=bit?min(24,max(0,p->run)+2):max(-24,min(0,p->run)-2);
            p->mass[bit]=min(65535,256+decay(p->mass[bit],now-p->at[bit]));
            p->previous[bit]=p->at[bit]?p->loss[bit]:loss;
            p->at[bit]=now;p->loss[bit]=loss;p->score[bit]=z;
        }
    }
};
struct Model {
    int w[3][256][81]={},*g[3],x[81],n=0;
    int index,depth; U coded; U visits[256]={};int frac;
    int predict(const Count& c,int pre,int k,int z,int mode){
        g[0]=w[0][k];g[1]=w[1][pre];g[2]=w[2][clamp(16+(z>>7),0,31)];
        n=56;copy(c.x,c.x+56,x);
        for(int j=0;j<3;j++)if(mode&(1<<j)){
            copy(c.x+56+8*j,c.x+64+8*j,x+n);n+=8;
        }
        if(options&2)x[n++]=c.radix.feature(k,pre);
        frac=(options&16)?min(8,Count::lg(++visits[pre])/2):0;
        int64_t sum=0;
        for(int j=0;j<n;j++)sum+=int64_t(g[0][j]+g[1][j]+g[2][j])*x[j];
        int id=4096+clipScore(z+int(sum>>((options&16)?20:12)));
        int d=(options&1)?min(24,12+Count::lg(1+c.evidence)/2):16;
        index=id; depth=d; coded=fine[d][id];
        return prob[id];
    }
    void update(int bit,int q,int){
        for(int j=0;j<n;j++){
            if(options&16){
                int step=scaled((bit*65536-q)*x[j],14-frac)*(1<<(8-frac));
                for(auto r:g)r[j]=clamp(r[j]+step,-16777216,16777216);
                continue;
            }
            int step=scaled((bit*65536-q)*x[j],14);
            for(auto r:g)moveWeight(r[j],step);
        }
    }
};
