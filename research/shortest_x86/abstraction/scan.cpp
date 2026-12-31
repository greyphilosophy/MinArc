// Reuse the exact downward-rounded charge and implied-bit schedule.
#define MINARC_COLLECT_ONLY
#include "../quant/envelope.cpp"

constexpr U BYTE = 1ull << 27;
static void fold(unsigned n) {
    for(unsigned i=0;i<n/2;i++)
        for(int j=0;j<16;j++) cells[i][j]+=cells[i+n/2][j];
}

static void sample() {
    // The screen proposes a second grammar only. It never excludes one.
    for(unsigned t=1;t<=8;t++) {
        collect(4,t,1u<<19);
        for(unsigned n=B;n>256;n/=2) fold(n);
        U gain=0;
        for(unsigned i=0;i<256;i++)
            gain+=cells[i][8]-*std::min_element(cells[i].begin(),cells[i].end());
        printf("%u %llu\n",t,(unsigned long long)gain);
    }
}

static void recode(unsigned tap, int grid, unsigned n, bool sparse, U lower) {
    std::vector<int> weights;
    FILE *out=fopen("weights","wb");
    assert(out);
    for(unsigned i=0;i<n;i++) {
        auto &c=cells[i];
        int idx=std::min_element(c.begin(),c.end())-c.begin();
        if(sparse && c[8]-c[idx]<=3*BYTE) idx=8;
        weights.push_back(idx-8);
        assert(fputc(idx,out)!=EOF);
    }
    assert(fclose(out)==0);
    Coder coder;
    Reader reader;
    for(int pass=0;pass<2;pass++) {
        unsigned h=0;
        for(unsigned i=0;i<N;i++) {
            auto t=trace[i];
            int w=weights[key(h,t.p,tap)&(n-1)];
            int p=t.p+w*grid*(std::min<int>(t.p,32767-t.p)/128);
            h=2*h+t.y;
            if(i>=first && implied[(i-first)/8]) continue;
            if(!pass) coder.add(p,t.y);
            else assert(reader.read(p)==t.y);
        }
        if(!pass) {
            coder.finish("stream");
            const uint8_t tail[4]={};
            reader.init("stream",tail);
        }
    }
    assert(coder.data.size()*BYTE>=lower);
}

int main(int argc,char **argv) {
    assert(argc==2 || argc==5);
    load();
    for(unsigned q=0;q<32768;q++) loss[q]=cost(2*q+1);
    if(std::string(argv[1])=="sample") {sample();return 0;}
    unsigned tap=std::stoul(argv[1]);
    assert(tap<=8);
    for(int grid:{1,4,16}) {
        collect(grid,tap);
        for(unsigned n=B;n;n/=2) {
            U base=0,best=0;
            std::array<U,18> excess{};
            for(unsigned i=0;i<n;i++) {
                auto &c=cells[i];
                U m=*std::min_element(c.begin(),c.end());
                base+=c[8]; best+=m;
                U gain=c[8]-m;
                for(int d=0;(n>>d)>0;d++) {
                    U price=(3*BYTE)>>d;
                    if(gain>price) excess[d]+=gain-price;
                }
            }
            printf("%d %u %llu %llu",grid,n,(unsigned long long)base,(unsigned long long)best);
            for(int d=0;(n>>d)>0;d++) printf(" %llu",(unsigned long long)excess[d]);
            puts("");
            if(argc==5 && grid==std::stoi(argv[2]) && n==std::stoul(argv[3])) {
                recode(tap,grid,n,std::stoi(argv[4]),best);
                return 0;
            }
            fold(n);
        }
    }
}
