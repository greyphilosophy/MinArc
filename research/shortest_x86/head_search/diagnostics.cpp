// Frozen predictors are side inputs. Only the router and correction state are replayed.
#define MINARC_COLLECT_ONLY
#include "../quant/envelope.cpp"
#ifdef NDEBUG
#error Validation requires assertions
#endif

constexpr unsigned K=12, P=9;
using Bank=std::array<unsigned,K>;
using Plan=std::array<unsigned,P>;
static unsigned short inputs[K][N];
static unsigned charge(unsigned p,unsigned y){return loss[y?p:32767-p];}

struct Race {
    U risk[K]={};
    unsigned choose(unsigned n) const {
        return std::min_element(risk,risk+n)-risk;
    }
    void update(const unsigned *p,unsigned n,unsigned y){
        for(unsigned j=0;j<n;j++) risk[j]+=charge(p[j],y)-(risk[j]>>6);
    }
};
struct Correction {
    int error=0;
    unsigned forecast(unsigned p) const {
        // Dampen probability corrections near certainty.
        int shift=(error/64)*int(std::min(p,32767-p))/65536;
        return std::clamp(int(p)+shift,0,32767);
    }
    void update(unsigned p,unsigned y){
        error+=int(y*32768)-int(p)-error/64;
    }
};
struct Model {
    Race global, local[12][16], adaptive[12][16];
    Correction correction[4][65536];
    unsigned history=0, misses=0;
    unsigned context[4], cell;
    Plan predict(const Bank &p,unsigned count,unsigned file,unsigned spread){
        cell=(p[0]>>12)*2+(spread>=1024);
        context[0]=file*16+cell;
        context[1]=(history&255)*16+cell;
        context[2]=(history&4095)*16+cell;
        context[3]=(misses&255)*16+cell;
        Plan q{};
        q[0]=p[0];
        q[1]=p[global.choose(count)];
        q[2]=p[local[file][cell].choose(count)];
        for(unsigned j=0;j<4;j++)
            q[3+j]=correction[j][context[j]].forecast(p[0]);
        q[7]=q[adaptive[file][cell].choose(7)];
        return q;
    }
    void observe(const Bank &p,const Plan &q,unsigned count,unsigned file,unsigned y,bool coded){
        if(coded){
            global.update(p.data(),count,y);
            local[file][cell].update(p.data(),count,y);
            adaptive[file][cell].update(q.data(),7,y);
            for(unsigned j=0;j<4;j++)correction[j][context[j]].update(p[0],y);
        }
        history=2*history+y;
        misses=2*misses+(y!=(p[0]>=16384));
    }
};
struct Stats {
    U events=0,wrong=0,severe=0,baseline=0,best=0,wrongCost=0;
    void add(unsigned y,unsigned base,unsigned oracle){
        events++;
        baseline+=charge(base,y);
        best+=charge(oracle,y);
        unsigned good=y?oracle:32767-oracle;
        if(good<16384){wrong++;wrongCost+=charge(oracle,y);}
        if(good<2048)severe++;
    }
    void print() const {
        printf("[%llu,%llu,%llu,%llu,%llu,%llu]",(unsigned long long)events,
          (unsigned long long)wrong,(unsigned long long)severe,(unsigned long long)baseline,
          (unsigned long long)best,(unsigned long long)wrongCost);
    }
};
int main(int argc,char **argv){
    unsigned count=argc;
    assert(count>=2 && count<=K);
    load();
    for(unsigned i=0;i<N;i++)inputs[0][i]=trace[i].p;
    for(unsigned j=1;j<count;j++){
        FILE *f=fopen(argv[j],"rb");
        assert(f);
        for(unsigned i=0;i<N;i++){
            Row r;
            assert(fread(&r,4,1,f)==1 && r.file==trace[i].file && r.y==trace[i].y && r.p<32768);
            inputs[j][i]=r.p;
        }
        assert(getc(f)==EOF && !ferror(f));
        fclose(f);
    }
    for(unsigned p=0;p<32768;p++)loss[p]=cost(2*p+1);
    Stats files[12],bins[4];
    Coder ac[P];
    Reader rd[P];
    U wrongCost[P]={}, extra[P]={};
    U totals[P]={},outside[P]={},gain[P]={},harm[P]={},expanded=0;
    for(int pass=0;pass<2;pass++){
        auto *m=new Model{};
        for(unsigned i=0;i<N;i++){
            unsigned file=trace[i].file;
            assert(file<12);
            Bank p{};
            for(unsigned j=0;j<count;j++)p[j]=inputs[j][i];
            auto [a,z]=std::minmax_element(p.begin(),p.begin()+count);
            unsigned spread=*z-*a;
            bool coded=i<first || !implied[(i-first)/8];
            Plan q=m->predict(p,count,file,spread);
            // On replay the adaptive decoder supplies the outcome. Implied
            // object bits use the existing prevalidated deterministic trace.
            unsigned y=pass && coded ? rd[7].read(q[7]) : trace[i].y;
            assert(y==trace[i].y);
            if(coded){
                q[8]=y?*z:*a; // hindsight only, never offered to adaptive
                if(!pass){
                    files[file].add(y,q[0],q[8]);
                    bins[(spread>=128)+(spread>=1024)+(spread>=4096)].add(y,q[0],q[8]);
                    unsigned best=charge(q[8],y);
                    for(unsigned j=0;j<P;j++){
                        ac[j].add(q[j],y);
                        unsigned c=charge(q[j],y),base=charge(q[0],y);
                        totals[j]+=c;
                        if((y?q[8]:32767-q[8])<16384)wrongCost[j]+=c;
                        if(c<charge(q[8],y))extra[j]+=charge(q[8],y)-c;
                        outside[j]+=q[j]<*a || q[j]>*z;
                        if(c<base)gain[j]+=base-c;else harm[j]+=c-base;
                        best=std::min(best,c);
                    }
                    expanded+=best;
                }else for(unsigned j=0;j<P;j++)if(j!=7)assert(rd[j].read(q[j])==y);
            }
            m->observe(p,q,count,file,y,coded);
        }
        delete m;
        if(!pass)for(unsigned j=0;j<P;j++){
            ac[j].finish("stream");
            const uint8_t side[4]={};
            rd[j].init("stream",side);
        }
    }
    printf("{\"plans\":[");
    for(unsigned j=0;j<P;j++){
        assert(totals[j]<=U(ac[j].data.size())<<27);
        printf("%s[%zu,%llu,%llu,%llu,%llu,%llu,%llu]",j?",":"",ac[j].data.size(),
            (unsigned long long)totals[j],(unsigned long long)outside[j],
            (unsigned long long)gain[j],(unsigned long long)harm[j],
            (unsigned long long)wrongCost[j],(unsigned long long)extra[j]);
    }
    printf("],\"files\":[");
    for(unsigned j=0;j<12;j++){if(j)printf(",");files[j].print();}
    printf("],\"spread\":[");
    for(unsigned j=0;j<4;j++){if(j)printf(",");bins[j].print();}
    printf("],\"expanded_charge\":%llu}\n",(unsigned long long)expanded);
}
