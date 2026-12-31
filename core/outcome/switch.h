// Four forecasts share causal updates. Only the arithmetic interval restarts.
static constexpr U widths[]={64,256,1024,4096,16384};
using Forecasts=array<U,4>;
static Forecasts forecasts(int qp,const Model &m){
    int z=m.index-4096;
    return {m.coded,U(qp)<<14,fine[m.depth][4096+clipScore(z*15/16)],
            fine[m.depth][4096+clipScore(z*17/16)]};
}
static int tag(int p,int i){return p==4?2:p==i?1:3;}

struct Grid {
#ifndef MINARC_SWITCH_ELF
    using Row=array<AC,4>;
    vector<Row> rows;
    U width;
    explicit Grid(U w):width(w){}
    void add(U pos,int k,const Forecasts& f,int bit){
        if(!k && pos%width==0)rows.emplace_back();
        auto &row=rows.back();
        for(int j=0;j<4;j++)row[j].code<false>(f[j],bit);
    }
    Bits solve(const vector<array<U,4>>* prices=nullptr){
        // Suffix cost indexed by previous predictor, 4 means no predecessor.
        vector<array<B,5>> path(rows.size());
        array<W,5> next{};
        for(size_t t=rows.size();t-->0;){
            auto &row=rows[t];
            for(auto &a:row){a.pending++;a.emit(a.lo>>30);}
            auto tail=next;
            for(int p=0;p<=4;p++){
                next[p]=~W(0);
                for(int j=0;j<4;j++){
                    W cost=tag(p,j)+row[j].b.pos+tail[j];
                    if(cost<next[p]){next[p]=cost;path[t][p]=j;}
                }
            }
        }
        // Optional encoder diagnostics. No costs or backpointers go on the wire.
        if(getenv("MINARC_SWITCH_COSTS")){
            for(auto &row:rows){
                cerr<<"row "<<width;
                for(auto &a:row)cerr<<' '<<a.b.pos-2;
                cerr<<'\n';
            }
        }
        Bits out;
        int p=4;
        W rules=0,active=0;
        W tags=0,uses[4]={};
        for(size_t t=0;t<rows.size();t++){
            int j=path[t][p];
            if(prices){U len=prices->at(t)[j];rules+=len;active+=len>1;}
            tags+=tag(p,j);uses[j]++;
            if(p!=4)out.put(j!=p);
            if(j!=p)out.put(j,2);
            auto &b=rows[t][j].b;
            for(W i=0;i<b.pos;i++)out.put((b.v[i>>3]>>(7-i%8))&1);
            p=j;
        }
        if(out.pos!=next[4])throw runtime_error("switch cost mismatch");
        cerr<<"switch width="<<width<<" bits="<<out.pos<<" tags="<<tags<<" uses=";
        for(auto n:uses)cerr<<n<<' ';
        cerr<<'\n';
        if(prices)cerr<<"alphabet rules="<<rules<<" active="<<active<<" rows="<<rows.size()<<'\n';
        out.put(0,32);
        return out;
    }
#endif
};

struct Reader {
    U width=0;
    int choice=4;
    void start(AC &a){
        // The last read extended 32 bits beyond renormalizations.
        // Retain the two closing bits and reuse the 30 lookahead bits.
        if(choice!=4)a.b.pos-=30;
        if(choice==4 || a.b.get()){
            int j=a.b.get(2);
#ifdef MINARC_SWITCH_ELF
            if(j==choice)reject();
#else
            if(j==choice)throw runtime_error("redundant switch");
#endif
            choice=j;
        }
#ifdef MINARC_ALPHA
        if(derived::enabled){
#ifndef COMPACT_ALPHA
            W first=a.b.pos;
#endif
            derived::overlay.begin(a.b,alphabet::offset,alphabet::remaining);
#ifndef COMPACT_ALPHA
            if(alphabet::trace)cerr<<"derived "<<alphabet::offset<<" "<<first<<" "<<a.b.pos<<'\n';
#endif
        }
        if(alphabet::enabled)alphabet::begin(a.b);
#endif
        a.lo=0;a.hi=~0u;a.x=a.b.get(32);
    }
    void finish(AC &a){
        a.b.pos-=30;
#if defined(MINARC_SWITCH_ELF) && !defined(CAUSAL_ENCODE)
        U rest=a.b.bytes*8-a.b.pos;
        if(rest<32 || rest>39 || a.b.get(32) || a.b.get(rest-32))reject();
#else
        if(a.b.get(32) || a.b.v.size()*8-a.b.pos>7 ||
           a.b.get(int(a.b.v.size()*8-a.b.pos)))throw runtime_error("bad switch padding");
#endif
    }
};
#ifdef MINARC_SWITCH_ELF
static Reader reader{0,0};
#else
static Reader reader;
#endif
