#pragma once
// Included inside calibration after Input. A network is data, never native code.
// Rows share the same expression. Each iteration feeds the result back to
// the expression and moves up the current byte's prefix tree.
constexpr U discoveryMode=15;
struct Program {
    U seed=7919,rows=3,bits=11,rounds=1,rule=0,rate=2;
    Bytes ops{0};

    Bytes save()const{
        Bytes b{B(seed),B(seed>>8),B((rows-1)|((bits-8)<<2)|(rate<<4)|(rule<<6)),
                B((rounds-1)|((ops.size()-1)<<2))};
        b.insert(b.end(),ops.begin(),ops.end());
        return b;
    }
    static Program parse(const Bytes &b){
        require(b.size()>=5 && b[3]<16);
        Program p;
        p.seed=b[0]+256u*b[1];
        p.rows=1+(b[2]&3);p.bits=8+((b[2]>>2)&3);
        p.rate=(b[2]>>4)&3;p.rule=b[2]>>6;
        p.rounds=1+(b[3]&3);
        U len=1+(b[3]>>2);
        require(b.size()>=4+len);
        p.ops.assign(b.begin()+4,b.begin()+4+len);
        for(auto op:p.ops)require(op<8);
        return p;
    }
    U generate(const Input &i)const{
        U h=seed,p=i.prefix;
        for(U r=0;r<rounds;r++,p>>=1){
            for(B op:ops)switch(op){
                case 0:h+=(i.context*256u+p)*16+i.bucket;break;
                case 1:h=h*257+p;break;
                case 2:h=hash32(h);break;
                case 3:h=h*131+i.context;break;
                case 4:h=h*17+i.bucket;break;
                case 5:h^=U(i.delta+16)*0x9e3779b9u;break;
                case 6:h=h*33+i.depth+8*i.match+16*(i.sign>0);break;
                case 7:h=(h<<7)|(h>>25);break;
            }
        }
        return hash32(h);
    }
};

struct Machine {
    Program program;
    int w[32+4*2048]{};
    int x[6],prediction=0;
    U index[6];
    int forecast(const Input &i){
        index[0]=i.bucket;x[0]=16*i.sign;
        index[1]=16+i.depth+8*i.match;x[1]=i.delta;
        U h=program.generate(i),cols=1u<<program.bits;
        for(U j=0;j<program.rows;j++,h=hash32(h+1)){
            index[2+j]=32+j*cols+(h&(cols-1));
            x[2+j]=(h&cols)?10:-10;
        }
        int sum=0;
        for(U j=0;j<2+program.rows;j++)sum+=w[index[j]]*x[j];
        int shift=clamp(sum/256,-2048,2048);
        int delta=int(int64_t(shift)*i.q*(65536-i.q)/(1LL<<28));
        return prediction=clamp(i.q+delta,1,65535);
    }
    void learn(int bit){
        int err=65536*bit-prediction;
        if(program.rule==1)err=clamp(err,-16384,16384);
        int div=16384>>program.rate;
        for(U j=0;j<2+program.rows;j++){
            int &v=w[index[j]];
            int z=err*x[j];
            if(program.rule==2 && j>=2)z/=int(program.rows);
            if(program.rule==3)v-=v/256;
            v=clamp(v+(z+(z>=0?div/2:-div/2))/div,-16384,16384);
        }
    }
};

struct Trial {
    Machine m;
    AC ac;
    void update(int bit){
        ac.code<false>(U(m.prediction)<<14,bit);
        m.learn(bit);
    }
    Bytes packet(){
        Bytes out=m.program.save();
        auto body=finish(ac);
        out.insert(out.end(),body.begin(),body.end());
        return out;
    }
};

struct Discovery {
    static constexpr size_t budget=32768;
    struct Event {Input input;int bit;};
    vector<Event> sample;
    array<Trial,2> finalists;
    bool ready=false;
    U state=0x1852beefu;
    U draw(U n){state=hash32(state+1);return state%n;}
    void mutate(Program &p,U axis){
        switch(axis){
            case 0:p.seed=draw(65536);break;
            case 1:p.rows=1+draw(4);p.bits=8+draw(4);break;
            case 2:p.rounds=1+draw(4);break;
            case 3:p.rule=draw(4);p.rate=draw(4);break;
            case 4:p.ops[draw(p.ops.size())]=draw(8);break;
            case 5:
                if(p.ops.size()<4)p.ops.push_back(draw(8));
                else p.ops.pop_back();
                break;
        }
    }
    void select(){
        set<Bytes> seen;
        vector<pair<size_t,Bytes>> ranking;
        auto test=[&](const Program &p){
            // A hash or rotation of the seed alone has no causal input.
            if(all_of(p.ops.begin(),p.ops.end(),[](B op){return op==2||op==7;}))return;
            auto desc=p.save();
            if(!seen.insert(desc).second)return;
            Trial t;t.m.program=p;
            for(auto &e:sample){t.m.forecast(e.input);t.update(e.bit);}
            auto data=t.packet();
            // First minimize terminated bytes including the entire program.
            ranking.emplace_back(data.size(),desc);
        };
        test(Program{});
        Program second;second.ops={1};test(second);
        for(U j=0;j<30;j++){
            Program p;
            for(U k=0;k<4;k++)mutate(p,k);
            p.ops.resize(1+draw(4));
            for(auto &op:p.ops)op=draw(8);
            test(p);
        }
        for(int gen=0;gen<3;gen++){
            sort(ranking.begin(),ranking.end());
            auto parents=ranking;
            for(U j=0;j<24;j++){
                Program p=Program::parse(parents[j%4].second);
                mutate(p,(j/4+gen)%6);test(p);
            }
        }
        sort(ranking.begin(),ranking.end());
        // Different seeds for the same expression can tie at byte precision.
        // The two anchors guarantee that a second expression always exists.
        const auto bestOps=Program::parse(ranking.front().second).ops;
        auto other=find_if(ranking.begin()+1,ranking.end(),[&](const auto &r){
            return Program::parse(r.second).ops!=bestOps;
        });
        require(other!=ranking.end());
        iter_swap(ranking.begin()+1,other);
        cerr<<"discover "<<sample.size()<<" "<<ranking.size()<<"\n";
        for(U j=0;j<finalists.size();j++){
            auto &t=finalists[j];
            t.m.program=Program::parse(ranking[j].second);
            cerr<<"program "<<j<<" "<<ranking[j].first;
            for(B b:ranking[j].second)cerr<<" "<<U(b);
            cerr<<"\n";
            // Replay the screening events once. Continue this same interval.
            for(auto &e:sample){t.m.forecast(e.input);t.update(e.bit);}
        }
        ready=true;sample.clear();
    }
    void forecast(const Input &i){
        if(!ready)sample.push_back({i,0});
        else for(auto &t:finalists)t.m.forecast(i);
    }
    void update(int bit){
        if(ready){for(auto &t:finalists)t.update(bit);}
        else{
            sample.back().bit=bit;
            if(sample.size()==budget)select();
        }
    }
};
