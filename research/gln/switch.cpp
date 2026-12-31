// Encoder-only shared trajectory, independent interval decoding for all masks.
#define GLN_BATCH
#define main unused_native_main
#include "../../core/outcome/main.cpp"
#undef main
static_assert(GLN_CONTEXT==31);

struct __attribute__((packed)) Point {
    uint16_t index,qp;
    B depth;
    int8_t delta[5];
};
static_assert(sizeof(Point)==10);

void trace(U n){
    ifstream in("base.bin",ios::binary),raw("raw",ios::binary);
    ofstream out("points",ios::binary);
    B last[3]={};
    for(U i=0;i<n;++i){
        int pre=1,c=raw.get();
        for(int k=0;k<8;++k){
            Point v;
            if(!in.read((char*)&v,5) || v.index>8192 || v.depth<12 || v.depth>24)
                throw runtime_error("trace");
            int bit=(c>>(7-k))&1;
            glnsw::prepare(pre,k,last+2);
            copy_n(glnsw::delta,5,v.delta);
            glnsw::learn(bit,v.index);
            out.write((char*)&v,sizeof v);
            pre=2*pre+bit;
        }
        last[0]=last[1];last[1]=c;
    }
    out.close();
    if(!out || in.peek()!=EOF)throw runtime_error("point file");
}

void build(U n,int m){
    ifstream in("points",ios::binary),raw("raw",ios::binary);
    vector<Grid> grids;
    for(U w:widths)grids.emplace_back(w);
    for(U i=0;i<n;++i){
        Point row[8];
        if(!in.read((char*)row,sizeof row))throw runtime_error("points");
        int c=raw.get();
        for(int k=0;k<8;k++){
            const auto &v=row[k];
            int offset=0;
            for(int j=0;j<5;++j)if(m&(1<<j))offset+=v.delta[j];
            auto f=glnsw::corrected(v.qp,v.index,v.depth,offset);
            for(auto &g:grids)g.add(i,k,f,(c>>(7-k))&1);
        }
    }
    Bits best;
    int id=0;
    for(int j=0;j<int(grids.size());++j){
        auto b=grids[j].solve();
        if(!j || b.v.size()<best.v.size()){best=move(b);id=j;}
    }
    ofstream out("bits"+to_string(m),ios::binary);
    out.put(id);
    out.write((char*)best.v.data(),best.v.size());
    out.close();
    if(!out)throw runtime_error("stream");
}

void replay(U n){
    // Only the byte count and shared fitted metadata are supplied here.
    ifstream metadata("metadata",ios::binary);
    cfg.read(metadata,n);
    if(!metadata || metadata.peek()!=EOF || cfg.m!=NUMERIC || cfg.flags!=7)
        throw runtime_error("metadata");
    mask=NUMERIC;options=31;
    for(int m=0;m<32;++m){
        ifstream in("bits"+to_string(m),ios::binary);
        U id=in.get();
        if(id>=size(widths))throw runtime_error("grid");
        glnsw::readers[m].width=widths[id];
        auto &v=glnsw::streams[m].b.v;
        v.assign(istreambuf_iterator<char>(in),{});
    }
    vector<B> data(pad+n);
    AC unused;
    process<true>(data,unused);
    for(int m=0;m<32;++m)glnsw::readers[m].finish(glnsw::streams[m]);
    cout.write((char*)data.data()+pad,n);
    if(!cout.flush())throw runtime_error("output");
}
int main(int argc,char **argv) try {
    if(argc!=3)return 2;
    initialize();
    U n=stoul(argv[1]);
    int m=stoi(argv[2]);
    if(!n || n>block)return 2;
    if(m==-2)replay(n);
    else if(m==-1)trace(n);
    else if(m>=0 && m<32)build(n,m);
    else return 2;
    return 0;
} catch(const exception& e){cerr<<e.what()<<endl;return 1;}
