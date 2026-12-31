// Secondary matcher on the best registered glyphs. All parameters are
// chosen on completed lines before predicting the next line.
struct Warp {
    struct Offer { int cost; W row; };
    vector<Offer> offers;
    static W stroke(W x,int op){
        switch(op){
        case 1:return x|(x<<1);
        case 2:return x|(x>>1);
        case 3:return x&(x<<1);
        case 4:return x&(x>>1);
        default:return x;
        }
    }
    static int distance(W a,W b){
        // Charge an isolated missing or extra pixel more than a contour error.
        W far=(a&~(b|(b<<1)|(b>>1)))|(b&~(a|(a<<1)|(a>>1)));
        return __builtin_popcountll(a^b)+__builtin_popcountll(far);
    }
    void consider(const vector<W>& target,const vector<W>& glyph,int shift){
        int h=target.size(),n=glyph.size();
        auto row=[&](int r){
            if(r<0||r>=n)return W(0);
            W x=glyph[r];
            return shift<0?x>>(-shift):x<<shift;
        };
        // Permit one skipped or repeated line. For each displacement the
        // transition may occur anywhere in the prefix.
        for(int op=0;op<5;op++){
            int same=op?3:0,skip=same+4,repeat=skip;
            for(int r=0;r<h;r++){
                auto d=[&](int i){return distance(target[r],stroke(row(i),op));};
                skip=min(skip,same+4)+d(r+1);
                repeat=min(repeat,same+4)+d(r-1);
                same+=d(r);
            }
            for(int dy=-1;dy<=1;dy++){
                int c=dy<0?repeat:dy>0?skip:same;
                offers.push_back({c,stroke(row(h+dy),op)});
            }
        }
    }
    void select(){
        auto less=[](Offer a,Offer b){return tie(a.cost,a.row)<tie(b.cost,b.row);};
        size_t count=min<size_t>(64,offers.size());
        partial_sort(offers.begin(),offers.begin()+count,offers.end(),less);
        offers.resize(count);
    }
    void vote(int bit,W mask,W prefix,int *out) const {
        if(offers.empty())return;
        int base=offers.front().cost;
        int nearest[2]={64,64};
        U counts[2]={1,1};
        for(auto m:offers){
            int d=m.cost-base+6*__builtin_popcountll((m.row^prefix)&mask);
            int v=(m.row>>bit)&1;
            nearest[v]=min(nearest[v],d);
            counts[v]+=(1u<<18)>>min(d/3,19);
        }
        int vote=image::Dictionary::lg(counts[1])-image::Dictionary::lg(counts[0]);
        out[0]=8*vote;
        out[1]=16*(nearest[0]-nearest[1]);
        out[2]=vote*64/(8+base);
        out[3]=base<6?out[1]:0;
    }
};
