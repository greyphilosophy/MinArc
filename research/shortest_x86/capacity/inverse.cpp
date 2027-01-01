// Build with -I BENCH/incumbent for generated fork.h. Use a private cwd.
#define MINARC_COLLECT_ONLY
#include "../quant/envelope.cpp"
#ifdef NDEBUG
#error Assertions required
#endif
static Row alt[N];
static int step(int table,int s,int error){
    return table>>(2*s+error)&1;
}
static bool coded(unsigned i){return i<first || !implied[(i-first)/8];}
static int errorBit(unsigned i){return trace[i].y!=(trace[i].p>=16384);}
static int reward(Row r){return r.y?r.p:32767-r.p;}
static int regret(unsigned i,int s){
    int d=reward(trace[i])-reward(alt[i]);
    return s?d>0:d<0;
}
int main(int argc,char**argv){
    assert(argc==2);
    load();
    FILE *f=fopen(argv[1],"rb");
    assert(f && fread(alt,4,N,f)==N && fgetc(f)==EOF);
    fclose(f);
    for(unsigned i=0;i<N;i++)
        assert(alt[i].p<32768 && alt[i].file==trace[i].file && alt[i].y==trace[i].y);
    puts("table,start,states,misses,bytes");
    #pragma omp parallel for num_threads(3) schedule(dynamic)
    for(int table=0;table<16;table++){
        int suffix[2]={};
        for(unsigned i=N;i-->0;) if(coded(i)){
            int a=regret(i,0)+suffix[step(table,0,errorBit(i))];
            int b=regret(i,1)+suffix[step(table,1,errorBit(i))];
            suffix[0]=a; suffix[1]=b;
        }
        for(int start=0;start<2;start++){
            bool constant=step(table,start,0)==start && step(table,start,1)==start;
            if(constant && table!=15*start) continue;
            Coder ac;
            Reader rd;
            auto path="inverse-"+std::to_string(table)+".stream";
            for(int pass=0;pass<2;pass++){
                int s=start,miss=0;
                for(unsigned i=0;i<N;i++) if(coded(i)){
                    int q=s?alt[i].p:trace[i].p;
                    int y=pass?rd.read(q):trace[i].y;
                    assert(y==trace[i].y);
                    if(!pass) ac.add(q,y);
                    miss+=regret(i,s);
                    s=step(table,s,y!=(trace[i].p>=16384));
                }
                assert(miss==suffix[start]);
                if(!pass){
                    ac.finish(path.c_str());
                    const uint8_t tail[4]={};
                    rd.init(path.c_str(),tail);
                }
            }
            remove(path.c_str());
            printf("%d,%d,%d,%d,%zu\n",table,start,constant?1:2,suffix[start],ac.data.size());
        }
    }
}
