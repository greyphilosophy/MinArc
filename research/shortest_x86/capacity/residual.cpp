// Compile without NDEBUG. Run in a private work directory with forecast on stdin.
#define MINARC_COLLECT_ONLY
#include "../quant/envelope.cpp"
#ifdef NDEBUG
#error Replay checks require assertions
#endif

// Residual in units of 1/65536. Histories contain previous coded MAP errors.
static int innovation(int p,int y){return 65536*y-2*p-1;}
static bool skip(unsigned i){return i>=first && implied[(i-first)/8];}

int main(){
    load();
    long long blocks[4][256]={};
    unsigned h=0, seen=0;
    for(unsigned i=0;i<N;i++) if(!skip(i)){
        auto t=trace[i];
        for(unsigned d=1;d<=4 && 2*d<=seen;d++)
            blocks[d-1][h&((1u<<(2*d))-1)]+=innovation(t.p,t.y);
        h=2*h+(t.y!=(t.p>=16384));
        ++seen;
    }
    assert(seen==N-8064);
    for(unsigned d=1;d<=4;d++){
        for(unsigned j=0;j<(1u<<(2*d));j++) printf("%lld ",blocks[d-1][j]);
        puts("");
    }
    for(int depth=-1;depth<=4;depth++){
        for(int rate: {256,2048,16384,262144,1048576,8388608}){
            if(depth<0 && rate!=256) continue;
            Coder ac;
            Reader rd;
            for(int pass=0;pass<2;pass++){
                int state[256]={};
                unsigned history=0;
                for(unsigned i=0;i<N;i++) if(!skip(i)){
                    auto t=trace[i];
                    int p=t.p;
                    int &s=state[history];
                    int q=p+(s/rate)*std::min(p,32767-p)/256;
                    int y=pass?rd.read(q):t.y;
                    assert(y==t.y);
                    if(!pass) ac.add(q,y);
                    if(depth>=0){
                        s=std::clamp(s+innovation(q,y),-128*rate,128*rate);
                        history=(2*history+(y!=(p>=16384)))&((1u<<(2*depth))-1);
                    }
                }
                if(!pass){
                    ac.finish("residual.stream");
                    const uint8_t tail[4]={};
                    rd.init("residual.stream",tail);
                }
            }
            printf("%d %d %zu\n",depth,rate,ac.data.size());
            fflush(stdout);
        }
    }
}
