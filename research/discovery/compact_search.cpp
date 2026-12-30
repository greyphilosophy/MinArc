// Reuse MinArc's native forecast structure, grid solver and restart reader.
#define main unused_outcome_main
#include "../../core/outcome/main.cpp"
#undef main
#include "compact.h"
#include "switch_error.h"

struct Event { Forecasts f; B history; } __attribute__((packed));
static_assert(sizeof(Event)==17);

static void save(const string& name,const Bits& bits){
    ofstream out(name,ios::binary);
    out.write((const char*)bits.v.data(),bits.v.size());
    if(!out)throw runtime_error("write");
}
static AC openStream(const string& path){
    ifstream source(path,ios::binary);
    AC ac;
    ac.b.v.assign(istreambuf_iterator<char>(source),{});
    if(ac.b.v.empty())throw runtime_error("stream");
    return ac;
}

template<int mode> void scan(const vector<B>& raw,U width) {
    auto start=clock();
    string label=to_string(mode);
    vector<Grid> grids;
    vector<AC> intervals;
    vector<int> choices;
    Reader original;
    AC old;
    if constexpr(mode==4){
        old=openStream("base");
        original.width=width;
    }else{
        for(U w:widths)grids.emplace_back(w);
    }
    compact::Bank<mode,0> bank{};
    Correction control{};
    control.a=21;control.b=11;control.c=19;control.depth=1;
    ifstream trace("forecasts",ios::binary);
    vector<Event> events(8*16384);
    for(U i=0;i<raw.size();++i){
        if(!(i%16384) && !trace.read((char*)events.data(),sizeof(Event)*8*min<size_t>(16384,raw.size()-i)))
            throw runtime_error("trace");
        if constexpr(mode==4){
            if(i%width==0){
                original.start(old);
                intervals.emplace_back();
                choices.push_back(original.choice);
            }
        }
        for(U k=0;k<8;++k){
            const auto &ev=events[(i%16384)*8+k];
            auto f=ev.f;
            U bit=(raw[i]>>(7-k))&1;
            if constexpr(mode==4){
                U q=f[original.choice];
                if(old.code<true>(q)!=bit) throw runtime_error("base decode");
                bank.begin(q,k,ev.history);
                U p=bank.apply(q);
                if(control.predict(q)!=p) throw runtime_error("control drift");
                intervals.back().code<false>(p,bit);
                control.learn(bit);
            }else{
                bank.begin(f[0],k,ev.history);
                for(auto &p:f)p=bank.apply(p);
                for(auto &g:grids)g.add(i,k,f,bit);
            }
            bank.learn(bit);
        }
    }
    if constexpr(mode==4){
        original.finish(old);
        Bits out;
        int prev=4;
        for(U i=0;i<intervals.size();++i){
            auto &ac=intervals[i];
            ac.pending++;ac.emit(ac.lo>>30);
            if(prev!=4)out.put(choices[i]!=prev);
            if(choices[i]!=prev)out.put(choices[i],2);
            prev=choices[i];
            for(W j=0;j<ac.b.pos;j++)out.put((ac.b.v[j/8]>>(7-j%8))&1);
        }
        out.put(0,32);
        save("s4",out);
    }else{
        for(U i=0;i<grids.size();++i){
            auto &g=grids[i];
            auto bits=g.solve();
            save("s"+label+to_string(i),bits);
            ofstream costs("c"+label+to_string(i),ios::binary);
            for(auto& row:g.rows)for(auto &ac:row)wr(costs,ac.b.pos);
            if(!costs)throw runtime_error("costs");
        }
    }
    cout<<mode<<" "<<double(clock()-start)/CLOCKS_PER_SEC<<endl;
}
int main(int argc,char**argv){
    if(argc!=2)return 2;
    ifstream src("raw",ios::binary);
    vector<B> raw(istreambuf_iterator<char>(src),{});
    U width=stoul(argv[1]);
    scan<4>(raw,width);
    scan<0>(raw,width);scan<1>(raw,width);scan<2>(raw,width);scan<3>(raw,width);
}
