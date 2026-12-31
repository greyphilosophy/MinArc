#ifndef MINARC_SWITCH_ELF
#include "../codec.h"
#endif
// OCM3: all context state and mixer weights restart at the member boundary.
struct Cell {
    uint16_t tag;
    B count[2];
    void update(int bit) {
        B &yes=count[bit], &no=count[1-bit];
        if(yes<255) ++yes;
        if(no>5) no=3+no/2;
    }
};
#ifndef FLAGS
#define FLAGS 14
#endif
constexpr int N=(FLAGS&2)?48:24;
struct Mixer { int w[N]={}; };
static Mixer weights[640];
static int adjust[3][8192];
static int logs[256], prob[8193];
static U hash32(U x) {
    x ^= x>>16; x *= 0x7feb352d; x ^= x>>15; x *= 0x846ca68b; return x^(x>>16);
}
static void tables(){
    // Log odds in units of 1/16 bit and inverse in units of 1/256 bit.
    W v=1ull<<30;
    for(int i=0;i<=4096;i++){
        W a=v>>12,b=1<<18;
        prob[4096+i]=int((a*65536+(a+b)/2)/(a+b));
        prob[4096-i]=65536-prob[4096+i];
        v+=(v*2843+524288)>>20;
    }
    for(int n=0;n<256;n++){
        U x=4*n+1; int k=31-__builtin_clz(x);
        logs[n]=16*k+int(((x<<4)>>k)-16);
    }
}
#include "experts.h"
#include "refine.h"
#include "adapt.h"
#include "count.h"
#if !defined(MINARC_SWITCH_ELF) || defined(COMPACT_ALPHA)
#define MINARC_ALPHA
#include "alphabet.h"
#include "derived.h"
#endif
#include "switch.h"
#ifdef GLN_CONTEXT
#include "gln_switch.h"
#endif
#ifdef CAUSAL
#include "../sfx/causal.h"
#endif
#ifdef MINARC_SWITCH_ELF
static Params cfg{0,0,0};
#else
#include "derived_grid.h"
#include "alpha_grid.h"
static Params cfg;
#endif
constexpr int mode=7;
#ifdef MINARC_SWITCH_ELF
// Single extraction. Linux supplies zero-filled, lazily mapped storage.
static array<Cell,1<<25> cells;
static array<U,1<<21> last;
static Count state{};
template<bool decode> void process(array<B,LENGTH+pad>& data, AC& ac){
    Count *memory=&state;
#else
using Terms = array<int16_t,4>;
static vector<int16_t> scores;
static vector<Terms> terms;
// The training pass captures the same causal inputs the decoder will generate.
// Its base updates never depend on the output probability of either profile.
template<bool decode> void process(vector<B>& data, AC& ac){
    vector<Cell> cells(1<<25);
    vector<U> last(1<<21);
    unique_ptr<Count> memory;
    if constexpr(decode) if(options) memory=make_unique<Count>();
#endif
    Model layer; Errors errors; Guided learner;
    int stride=0; Net net; Hierarchy levels{}; Numeric numbers{};
#ifdef MINARC_SWITCH_ELF
    static_assert(decode);
#else
    vector<U> previous(mask&PERIOD?1<<18:0);
#endif

    U word=0,prev=0,older=0,classes=0,fold=0,col=0,match=0,len=0;
    for(U i=pad;i<data.size();i++){
        const B *p=data.data()+i;
        if(memory) memory->start(p,i-pad);
        // Score byte periods only on fully decoded history.
        if constexpr(FLAGS&8) if(i-pad>=2048 && (i-pad)%1024==0){
            int best=2048,lag=0,adjacent=0;
            for(int t=1;t<=512;t++){
                int loss=0;
                for(int j=1;j<=1024;j+=5){
#ifdef GLN_NIBBLE_COUNT
                    static constexpr B ones[]={0,1,1,2,1,2,2,3,1,2,2,3,2,3,3,4};
                    U value=p[-j]^p[-j-t];
                    loss+=ones[value&15]+ones[value>>4];
#else
                    loss+=__builtin_popcount(p[-j]^p[-j-t]);
#endif
                }
                if(t==1)adjacent=loss;
                if(loss<best){best=loss;lag=t;}
            }
            // Propose long periods from previous occurrences of sampled 4-grams.
            // Require three complete rows for the numerical predictors.
#ifndef MINARC_SWITCH_ELF
            if(mask&PERIOD){
                for(int j=1;j<=1024;j+=13){
                    U key;memcpy(&key,p-j-3,4);
                    U &entry=previous[hash32(key)>>14];
                    U distance=i-j-entry;bool found=entry!=0;entry=i-j;
                    if(!found||distance<=512||distance>(i-pad)/3)continue;
                    int loss=0;
                    for(int l=1;l<=1024;l+=5)
                        loss+=__builtin_popcount(p[-l]^p[-l-int(distance)]);
                    if(loss<best){best=loss;lag=distance;}
                }
            }
#endif
            stride=(lag>=2 && 5*best<4*adjacent && best<500)?lag:0;
        }
        U a=p[-1],b=p[-2],c=p[-3],d=p[-4],u=a|32;
        if(mask&RECURRENT)net.advance(a);
        if(mask&NUMERIC)numbers.start(p,stride);
        bool letter=u>=97&&u<=122;
        if(letter) word=word*263+u;
        else if(word){older=prev;prev=word;word=0;}
        classes=classes*8+(letter?1:a==32?2:a>=48&&a<=57?3:a==10?4:a<32?5:a>=128?6:7);
        fold=fold*32+(u&31);
        col=a==10?0:col+1;
        U h=a+256*b+65536*c+16777216*d;
        U &slot=last[hash32(h)&(last.size()-1)];
        if(len&&data[match]==a){++match;len=min(255u,len+1);}
        else{
            len=0;match=slot;
            if(match)while(len<128&&p[-1-int(len)]==data[match-1-len])++len;
            if(len<4)len=0;
        }
        slot=i;
        U h6=h*65537+p[-5]*256+p[-6],h8=h6*65537+p[-7]*256+p[-8];
        U keys[N]={0,a,h&65535,h&16777215,h,h6,h8,h8*257+p[-10],
            b,c,a+c*256,a+d*256,a+p[-5]*256,p[-4]*256u+p[-8],
            word,word*197+prev,word+older*271,prev*197+older+a*65537,
            classes&4095,classes,a+256*(classes&32767),fold,col%128*256+a};
        for(int j=0;j<23;j++)keys[j]=hash32(keys[j]+U(j)*2654435769u);
        U pre=1;
        if(stride){
            U top=p[-stride],up=p[-stride*2],left=p[-stride-1];
            U patch[]={top,top*256+up,top*256+a,top*256+left,
                top*256+p[1-stride],i%stride,(i%stride)*256+a,
                top*65536+left*256+a,up*65536+top*256+a};
            for(int t=0;t<9;t++)keys[t+14]=hash32(patch[t]+U(32+t)*2654435769u);
        }
        for(int k=0;k<8;k++){
            int x[N]={}; Cell* rows[23];int depth=0;
            U image[5]={};
            if(stride>16){
                // Align earlier rows at the current bit, independent of byte phase.
                auto row=[&](int t)->U{
                    return ((U(p[-t-1])<<16|U(p[-t])<<8|p[1-t])>>(11-k))&511;
                };
                U r=row(stride),s=row(2*stride),l=(a<<k)|(pre-(1u<<k));
                image[0]=(r>>3&7)*4+(l&3);
                image[1]=(r>>2&31)*16+(l&15);
                image[2]=image[1]*8+(s>>3&7);
                image[3]=r*256+(l&255);
                image[4]=image[2]*4+(s>>6&3);
            }
            for(int j=0;j<23;j++){
                U id=keys[j]+pre*0x9e3779b9u;
                if(stride>16&&j>=18)id=hash32(image[j-18]+U(j+50)*2654435769u);
                Cell &r=cells[id>>7]; rows[j]=&r;
                if(r.tag!=uint16_t(id))r={uint16_t(id),{0,0}};
                x[j]=logs[r.count[1]]-logs[r.count[0]];
                if(j<8&&x[j])depth=j;
                // A distinct vote when a context has only ever predicted one bit.
                if constexpr(FLAGS&2) x[j+24]=!r.count[0]||!r.count[1]?(x[j]>0?32:x[j]<0?-32:0):0;
            }
            bool active=len&&((256u+data[match])>>(8-k))==pre;
            x[23]=active?((data[match]>>(7-k)&1)?1:-1)*(32+logs[len]):0;
            Mixer* g[]={weights+k,weights+8+a,weights+264+pre,weights+520+depth+8*active+16*(classes&3)};
            int64_t sum=0;
            for(auto m:g)for(int j=0;j<N;j++)sum+=m->w[j]*x[j];
            int score=clamp(int(sum>>12),-4096,4096);
            int16_t features[4]={};
            if(mask&GROUPS)features[0]=levels.forecast(x,k,depth,active,stride!=0);
            if(mask&RECURRENT)features[1]=net.forecast(pre);
            if(mask&NUMERIC)features[2]=numbers.forecast(k,pre,i,stride!=0);
            score+=features[0]+features[1]+features[2];
            score=clamp(score,-4096,4096);
            int bin=clamp(16+(score>>7),0,31);
            int* corrections[]={adjust[0]+32*pre+bin,adjust[1]+32*a+bin,
                adjust[2]+32*(k*16+depth+8*active)+bin};
            int beforeCalibration=score,raw=prob[4096+score];
            if constexpr(FLAGS&4)for(auto w:corrections)score+=*w>>12;
            int q=prob[4096+clamp(score,-4096,4096)];
            features[3]=score-beforeCalibration;
            U pos=i-pad;
            int bit;
#ifndef MINARC_SWITCH_ELF
            if constexpr (!decode) {
                scores[pos*8+k]=clipScore(score);
                copy_n(features,4,terms[pos*8+k].begin());
                bit=(data[i]>>(7-k))&1;
            } else
#endif
            {
                int z=cfg.combine(clipScore(score),features);
                z=gain(errors.predict(z,pre,k),cfg.g);
                if(!k && pos%REGION==0) learner=Guided{};
                int action=cfg.actions[pos/REGION];
#ifdef GLN_SINGLE
                int s=z;
                if(action){
                    learner.x=clamp(z>>4,-96,96);
                    s=clipScore(z+((learner.x*learner.slope)>>16)
                        +(learner.phase[k]>>12)+(learner.prefix[pre]>>12));
                }
                int qp=prob[4096+s];
                if(memory){
#else
                int qp=action?learner.predict(z,k,pre):prob[4096+z];
                if(memory){
                    int s=action?clipScore(z+((learner.x*learner.slope)>>16)
                        +(learner.phase[k]>>12)+(learner.prefix[pre]>>12)):z;
#endif
                    memory->prepare(pre,s);
                    int qr=layer.predict(*memory,pre,k,s,mode);
#if defined(MINARC_ALPHA) && !defined(GLN_BATCH)
                    if(reader.width && !k && pos%reader.width==0){
                        alphabet::remaining=min(reader.width,U(data.size()-i));
                        alphabet::offset=pos;
                        reader.start(ac);
                    }
                    U probability=reader.width?forecasts(qp,layer)[reader.choice]:layer.coded;
                    if(derived::enabled){
                        auto& h=derived::current;
                        h=derived::model.predict(pos,pre,k,layer.coded);
                        U adjusted=derived::overlay.apply(pos,h,probability);
                        if(adjusted==0||adjusted==derived::ONE)++derived::hard;
                        else if(adjusted!=probability)++derived::changed;
                        probability=adjusted;
                    }
                    if(alphabet::enabled)probability=alphabet::decoder.restrictProb(pos,pre,probability);
                    if(alphabet::enabled && (probability==0||probability==(1u<<30)))++alphabet::implied;
                    bit=ac.code<true>(probability);
                    if(derived::enabled)derived::model.observe(pos,pre,k,derived::current,bit);
#else
#ifdef GLN_FIXED
                    if(!k && pos%GLN_FIXED==0)reader.start(ac);
#else
                    if(reader.width && !k && pos%reader.width==0)reader.start(ac);
#endif
#ifdef GLN_BATCH
                    bit=glnsw::step(qp,layer,pre,k,p,pos);
#elif defined(GLN_CONTEXT) && defined(MINARC_SWITCH_ELF)
                    bit=glnsw::step(ac,qp,layer,pre,k,p);
#elif defined(CAUSAL)
                    bit=causal::step(ac,layer,qp,x,k,pre,depth,active,stride!=0,p,pos);
#else
                    bit=ac.code<true>(reader.width?forecasts(qp,layer)[reader.choice]:layer.coded);
#endif
#endif
                    layer.update(bit,qr,mode);
                    memory->update(bit,qp,s);
                } else bit=ac.code<true>(U(qp)<<14);
                if(action) learner.learn(action,k,pre,bit*65536-qp);
                errors.learn(bit);
                data[i]|=bit<<(7-k);
            }
            if constexpr(FLAGS&4) for(auto w:corrections)
                *w=clamp(*w+((bit*65536-q)>>3),-4194304,4194304);
            int err=bit*65536-raw;
            if(mask&GROUPS)levels.learn(x,k,bit*65536,err);
            if(mask&RECURRENT)net.learn(pre,k,err);
            if(mask&NUMERIC)numbers.learn(err);
            for(int j=0;j<N;j++){
                constexpr int shift=(FLAGS&16)?16:(FLAGS&1)?12:14;
                int step=(err*x[j]+(1<<(shift-1)))>>shift;
                for(auto m:g)m->w[j]=clamp(m->w[j]+step,-65536,65536);
            }
            for(auto r:rows)r->update(bit);
            pre=2*pre+bit;
            if(k==7&&memory)memory->radix.update(pre&255);
        }
    }

}

// Joint logistic fit for the four additive contributions. The base predictor
// trajectory is fixed. Sample one bit in thirteen, then measure full packets.
#ifndef MINARC_SWITCH_ELF
static void fitTerms(Params& c,const vector<int16_t>& scores,const vector<B>& src){
    const auto& v=terms;
    double d[4]={};
    for(int it=0;it<6;it++){
        double a[4][5]={};
        for(int j=0;j<4;j++){a[j][j]=16;a[j][4]=-16*d[j];}
        for(U i=0;i<v.size();i+=13){
            double z=scores[i];double x[4];
            for(int j=0;j<4;j++){
                z+=v[i][j]*d[j];x[j]=v[i][j]*0.002707606174062286;
            }
            double q=1/(1+exp2(-z/256)),r=((src[i>>3]>>(7-(i&7)))&1)-q;
            for(int j=0;j<4;j++){
                a[j][4]+=r*x[j];
                for(int k=0;k<4;k++)a[j][k]+=q*(1-q)*x[j]*x[k];
            }
        }
        for(int j=0;j<4;j++){
            double pivot=a[j][j];
            for(int k=j;k<=4;k++)a[j][k]/=pivot;
            for(int l=0;l<4;l++)if(l!=j){
                double t=a[l][j];
                for(int k=j;k<=4;k++)a[l][k]-=t*a[j][k];
            }
        }
        for(int j=0;j<4;j++)d[j]=clamp(d[j]+a[j][4],-2.,2.);
    }
    for(int j=0;j<4;j++)c.delta[j]=int(round(4096*d[j]));
}
// The real-valued logistic objective is convex. Histogram aggregation makes
// its derivative cheap. Decoder receives only the chosen Q12 integer gain.
int fit(const vector<int16_t>& v,const vector<B>& src){
    int h[8193]={};long long target=0;
    for(U i=0;i<v.size();i++){
        int s=v[i];h[s+4096]++;
        if((src[i>>3]>>(7-(i&7)))&1)target+=s;
    }
    double lo=.5,hi=1.5;
    for(int it=0;it<34;it++){
        double mid=(lo+hi)/2,d=-double(target);
        for(int s=-4096;s<=4096;s++)if(h[s+4096])
            d+=double(h[s+4096])*s/(1+exp2(-mid*s/256));
        if(d<0)lo=mid;else hi=mid;
    }
    return int(round(2048*(lo+hi)));
}
void emit(const vector<int16_t>& v,const vector<B>& src,Params& c,const string& path){
    AC stream;
    U n=src.size();
    for(U base=0;base<n;base+=REGION){
        int count=(c.flags&GUIDE)?4:1;
        AC candidates[4]; Guided learners[4];
        for(int a=0;a<count;a++){
            candidates[a].lo=stream.lo;candidates[a].hi=stream.hi;
            candidates[a].pending=stream.pending;
        }
        for(U i=base;i<min(n,base+REGION);i++){
            int pre=1;
            for(int k=0;k<8;k++){
                int s=gain(v[i*8+k],c.g),bit=(src[i]>>(7-k))&1;
                candidates[0].code<false>(U(prob[4096+s])<<14,bit);
                for(int a=1;a<count;a++){
                    int q=learners[a].predict(s,k,pre);
                    candidates[a].code<false>(U(q)<<14,bit);
                    learners[a].learn(a,k,pre,bit*65536-q);
                }
                pre=pre*2+bit;
            }
        }
        auto cost=[](AC& a){return a.b.pos+a.pending;};
        int best=0;
        for(int a=1;a<count;a++)if(cost(candidates[a])<cost(candidates[best]))best=a;
        if(count>1)c.actions.push_back(best);
        auto& win=candidates[best];stream.lo=win.lo;stream.hi=win.hi;stream.pending=win.pending;
        for(W i=0;i<win.b.pos;i++)stream.b.put((win.b.v[i>>3]>>(7-(i&7)))&1);
    }
    stream.finish();
    ofstream f(path,ios::binary);
    f.write("OCM4",4);wr(f,n);wr(f,crc32(0,src.data(),n));c.write(f);
    f.write((char*)stream.b.v.data(),stream.b.v.size());f.close();if(!f)throw runtime_error("OCM4 write failed");
}

// Fit both models once. The adaptive layer uses the same OCM4 predictions,
// including the actions actually transmitted, without reading future bits.
static void encode(vector<B> &data, const string &ocm, const string &adaptive, const char *local,const char *alpha,const char *history){
    const U n=data.size()-pad;
    scores.resize(8*n);
    terms.resize(8*n);
    mask=cfg.m=NUMERIC;
    cfg.flags=SEARCH | RESIDUAL | GUIDE;
    AC stream;
    process<false>(data,stream);
    vector<B> src(data.begin()+pad,data.end());
    fitTerms(cfg,scores,src);
    Errors errors;
    for(U i=0;i<n;i++){
        int pre=1;
        for(int k=0;k<8;k++){
            U j=i*8+k;
            scores[j]=errors.predict(cfg.combine(scores[j],terms[j].data()),pre,k);
            int bit=(src[i]>>(7-k))&1;
            errors.learn(bit);
            pre=2*pre+bit;
        }
    }
    vector<Terms>().swap(terms);
    cfg.g=fit(scores,src);
    emit(scores,src,cfg,ocm);
    AlphaGrid recursive;
    derived::DerivedGrid predicted;
    vector<Grid> grids;
    AC calibrated[2];
    bool audit=local && getenv("MINARC_SWITCH_COSTS");
    if(local)for(U w:widths)grids.emplace_back(w);
    options=31;
    auto memory=make_unique<Count>();
    Model layer;
    Guided learner;
#ifdef GLN_CAPTURE
    ofstream trace("base.bin",ios::binary);
#endif
    for(U i=0;i<n;i++){
        if(i%REGION==0) learner=Guided{};
        int action=cfg.actions[i/REGION],pre=1;
        memory->start(data.data()+pad+i,i);
        for(int k=0;k<8;k++){
            int bit=(src[i]>>(7-k))&1;
            int z=gain(scores[i*8+k],cfg.g);
            int qp=action?learner.predict(z,k,pre):prob[4096+z];
            int s=action?clipScore(z+((learner.x*learner.slope)>>16)
                +(learner.phase[k]>>12)+(learner.prefix[pre]>>12)):z;
            memory->prepare(pre,s);
            int qr=layer.predict(*memory,pre,k,s,mode);
#ifdef GLN_CAPTURE
            const uint16_t pair[]={uint16_t(layer.index), uint16_t(qp)};
            trace.write(reinterpret_cast<const char*>(pair),4);
            trace.put(layer.depth);
#endif
            stream.code<false>(layer.coded,bit);
            auto f=forecasts(qp,layer);
            for(auto &g:grids)g.add(i,k,f,bit);
#ifdef MINARC_GRID_PROGRESS
            MINARC_GRID_PROGRESS(grids,n,i,k);
#endif
            if(history){
                auto h=derived::model.predict(i,pre,k,f[0]);
                predicted.hints.push_back(h);
                derived::model.observe(i,pre,k,h,bit);
            }
            if(alpha)recursive.add(i,k,f,src,grids.back(),history?&predicted:nullptr);
            if(audit)for(int j=0;j<2;j++)calibrated[j].code<false>(f[2+j],bit);
            layer.update(bit,qr,mode);
            memory->update(bit,qp,s);
            if(action) learner.learn(action,k,pre,bit*65536-qp);
            pre=2*pre+bit;
        }
        memory->radix.update(src[i]);
    }
    stream.finish();
    ofstream out(adaptive,ios::binary);
    out.write("OC5A",4);
    wr(out,n);wr(out,crc32(0,src.data(),n));
    cfg.write(out);
    out.put(options);
    out.write((char*)stream.b.v.data(),stream.b.v.size());
    out.close();
    if(!out) throw runtime_error("adaptive write failed");
    if(alpha){
        auto b=recursive.grid.solve(&recursive.prices);
        ofstream file(alpha,ios::binary);
        file.write("OCRA",4);wr(file,n);wr(file,crc32(0,src.data(),n));
        cfg.write(file);file.put(options);file.put(std::size(widths)-1);
        file.write((char*)b.v.data(),b.v.size());file.close();
        if(!file)throw runtime_error("alphabet write failed");
    }
    if(history){
        cerr<<"predictor-derived packet\n";
        auto b=predicted.grid.solve(&predicted.prices);
        ofstream file(history,ios::binary);
        file.write("OCPD",4);wr(file,n);wr(file,crc32(0,src.data(),n));
        cfg.write(file);file.put(options);file.put(std::size(widths)-1);
        file.write((char*)b.v.data(),b.v.size());file.close();
        if(!file)throw runtime_error("history write failed");
    }
    if(local){
#ifdef GLN_CAPTURE
        trace.close();
        if(!trace) throw runtime_error("forecast trace write failed");
#endif
        if(audit){
            for(auto &a:calibrated)a.finish();
            cerr<<"fixed "<<calibrated[0].b.v.size()<<' '<<calibrated[1].b.v.size()<<'\n';
        }
        Bits best;
        int id=0;
        for(int j=0;j<int(grids.size());j++){
            auto b=grids[j].solve();
            if(!j || b.v.size()<best.v.size()){best=move(b);id=j;}
        }
        ofstream file(local,ios::binary);
        file.write("OCSW",4);wr(file,n);wr(file,crc32(0,src.data(),n));
        cfg.write(file);file.put(options);file.put(id);
        file.write((char*)best.v.data(),best.v.size());file.close();
        if(!file)throw runtime_error("switch write failed");
    }
}

static int decode_packet(istream& in, U size) {
    char sig[4];
    if(!in.read(sig,4)) return 2;
    derived::enabled=!memcmp(sig,"OCPD",4);
    alphabet::enabled=derived::enabled||!memcmp(sig,"OCRA",4);
    bool local=alphabet::enabled||!memcmp(sig,"OCSW",4);
    bool adaptive=local || !memcmp(sig,"OC5A",4);
    if(!adaptive && memcmp(sig,"OCM4",4)) return 2;
    U n=rd(in),crc=rd(in);
    if(!n || n>block) return 2;
    cfg.read(in,n);
    mask=cfg.m;
    if(mask!=NUMERIC || cfg.flags!=7) return 2;
    if(adaptive){
        options=in.get();
        if(options!=31) return 2;
    }
    if(local){
        U id=in.get();
        if(id>=std::size(widths))return 2;
        reader.width=widths[id];
        if(alphabet::enabled&&reader.width!=alphabet::spanBytes)return 2;
    }
    if(!in || in.tellg()>size-5) return 2;
    U bytes=size-U(in.tellg());
    AC ac;
    vector<B> data(n+pad);
    ac.b.v.resize(bytes);
    if(!in.read((char*)ac.b.v.data(),bytes)) return 2;
    if(!local)ac.x=ac.b.get(32);
    process<true>(data,ac);
    if(derived::enabled&&alphabet::trace)cerr<<"hard "<<derived::hard<<" adjusted "<<derived::changed<<'\n';
    if(alphabet::enabled&&alphabet::trace)
        cerr<<"implied "<<alphabet::implied<<" end "<<ac.b.pos-30<<'\n';
    if(local)reader.finish(ac);else ac.check_end();
    if(crc32(0,data.data()+pad,n)!=crc) return 2;
    cout.write((char*)data.data()+pad,n);
    return !cout.flush();
}

#ifdef MINARC_SFX
extern "C" const char packet[], packet_end[];
int main() try {
    initialize();
    string bytes(packet,packet_end);
    istringstream in(bytes);
    return decode_packet(in,bytes.size());
#else
int main(int argc,char **argv) try {
    if(argc!=3 && argc!=5 && argc!=6 && argc!=7 && argc!=8) return 2;
    ifstream in(argv[2],ios::binary|ios::ate);
    if(!in || in.tellg()<=0 || in.tellg()>block+1) return 2;
    U size=in.tellg();
    in.seekg(0);
    initialize();
    if(argc>=5 && string(argv[1])=="encode"){
        if(size>block) return 2;
        vector<B> data(pad+size);
        if(!in.read((char*)data.data()+pad,size)) return 2;
        encode(data,argv[3],argv[4],argc>=6?argv[5]:nullptr,argc>=7?argv[6]:nullptr,argc==8?argv[7]:nullptr);
        return 0;
    }
    if(argc!=3 || string(argv[1])!="decode") return 2;
    return decode_packet(in,size);
#endif
} catch(const exception& e){
    cerr<<e.what()<<endl;
    return 2;
}
#endif
