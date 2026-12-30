// A file-local predictor bank. The chosen packet never controls learning.
#include "predict.hpp"

constexpr int modes=6;
constexpr U automatic=255;
constexpr U tagBase=128;
constexpr U scale=1024;

// Times are one-based byte positions. Zero means unseen.
struct Gaps {
    W last=0, low=0, high=0, window[4]{};
    void add(W now) {
        if (last) {
            W gap=now-last;
            low=low ? min(low,gap) : gap;
            high=max(high,gap);
            for (int j=3;j>0;--j) window[j]=window[j-1];
            window[0]=gap;
        }
        last=now;
    }
    U feature(W now, bool rolling) const {
        if (!window[1]) return 0;
        W lo=low, hi=high;
        if (rolling) {
            lo=hi=window[0];
            for (W v:window) if (v) {lo=min(lo,v); hi=max(hi,v);}
        }
        W elapsed=now-last;
        return elapsed<lo ? 1 : elapsed==lo ? 2 : elapsed<hi ? 3 : elapsed==hi ? 4 : 5;
    }
};

struct History {
    int tally=0;
    Gaps outcome[2];
};

struct Bank {
    Predictor base{1u<<23};
    vector<B> past;
    // Keys are (previous byte or sentinel 256) * 256 + partial byte.
    vector<History> memory=vector<History>(257*256);
    Counts layer1[64][8][8]{}, layer2[64][levels+1][8]{};
    Counts bias[64][9][8]{}, timing[2][64][36]{};
    W position=0;
    U trail1=0,trail2=0;

    // op 0 measures all paths, 1 observes an externally decoded member,
    // 2 decodes the one arithmetic stream identified by its tag.
    void frame(U op,U path,U n,const vector<B> &input) {
        array<AC,modes> coder;
        if (op==2) {
            auto &c=coder[path];
            c.b.v=input;
            c.x=c.b.get(32);
        }
        U start=past.size();
        vector<B> data=past;
        data.resize(start+n);
        base.run(data,start,true,[&](U i,int bit,U prefix,U guess,U p,U depth,U recent) {
            const W now=position+(i-start)+1;
            U byte=i ? data[i-1] : 256;
            U key=byte*256+prefix;
            History &h=memory[key];
            // Each correction predicts the mistakes left by its predecessor.
            U q[modes]={p};
            Counts &a=layer1[confidence(p)][bit][trail1];
            q[1]=adjust(p,a);
            Counts &b=layer2[confidence(q[1])][depth][trail2];
            q[2]=adjust(q[1],b);
            int band=clamp(h.tally/256,-4,4)+4;
            Counts &c=bias[confidence(q[2])][band][recent&7];
            q[3]=adjust(q[2],c);
            Counts *g[2];
            for (int j=0;j<2;++j) {
                U index=6*h.outcome[0].feature(now,j==0)+h.outcome[1].feature(now,j==0);
                g[j]=&timing[j][confidence(q[3])][index];
                q[4+j]=adjust(q[3],*g[j]);
            }
            U error;
            if (op==2) error=coder[path].code<true>(q[path]);
            else {
                error=((input[i-start]>>bit)&1)^guess;
                if (op==0) for (int j=0;j<modes;++j)
                    coder[j].code<false>(q[j],error);
            }
            a.add(error); b.add(error); c.add(error);
            for (auto cell:g) cell->add(error);
            trail1=((trail1<<1)|(error^(q[0]>one/2)))&7;
            trail2=((trail2<<1)|(error^(q[1]>one/2)))&7;
            h.tally=h.tally-h.tally/32+int(error*scale)-int(q[2]>>20);
            h.outcome[error].add(now);
            return error;
        });
        position+=n;
        past.assign(data.end()-min<size_t>(16,data.size()),data.end());
        if (op==0) {
            int best=0;
            for (int j=0;j<modes;++j) {
                coder[j].finish();
                wr(cout,1+coder[j].b.v.size());
                if (coder[j].b.v.size()<coder[best].b.v.size()) best=j;
            }
            if (path!=automatic) best=path;
            cout.put(char(tagBase+best));
            const auto &buf=coder[best].b.v;
            cout.write(reinterpret_cast<const char*>(buf.data()),buf.size());
        } else if (op==2) {
            coder[path].check_end();
            cout.write(reinterpret_cast<const char*>(data.data()+start),n);
        } else cout.put(0);
        cout.flush();
    }
};

int main() try {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    auto bank=make_unique<Bank>();
    while (cin.peek()!=EOF) {
        U op=cin.get(),path=cin.get(),n=rd(cin),size=rd(cin);
        if (!cin || op>2 || (path>=modes && !(op==0 && path==automatic)) ||
            !n || n>block || (op!=2 ? size!=n : size<4 || size>4*n+16))
            throw runtime_error("invalid bank request");
        vector<B> input(size);
        if (!cin.read(reinterpret_cast<char*>(input.data()),size)) return 1;
        bank->frame(op,path,n,input);
        if (!cout) return 1;
    }
    return 0;
} catch (const exception &e) {
    cerr<<e.what()<<'\n';
    return 1;
}
