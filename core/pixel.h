// Adaptive mixture of separately trained local logistic predictors.
struct Pixel {
    // Categorical input embeddings and fixed alternating output signs.
    // The clipped hidden layer learns from its own one-step prediction.
    struct Network {
        static constexpr int H=128, F=50;
        int w[F][256][H],hidden[H];
        U features[F];
        Network(){
            U seed=1;
            for(auto &table:w)for(auto &row:table)for(auto &v:row){
                seed=1664525*seed+1013904223;
                v=int(seed>>24)-128;
            }
        }
        int used,shift;
        bool paired=false, wide=false;
        static U rotate(U x){return ((x<<3)&255)|(x>>5);}
        // Store the combined contribution in table 14, retaining table 7
        // so each component can still saturate independently.
        void pairTables(){
            for(U x=0;x<256;x++)for(int i=0;i<H;i++)
                w[14][rotate(x)][i]+=w[7][x][i];
            paired=true;
        }
        int forward(U *rows,U length,U height,int *x,U mode,U column){
            features[0]=rows[0]&255;
            for(int j=1;j<=6;j++)features[j]=(rows[j]>>8)&255;
            features[7]=length+32*(rows[0]&7);
            features[8]=height+32*((rows[1]>>11)&7);
            features[9]=(rows[0]&15)+16*((rows[1]>>10)&15);
            auto band=[](int v){return U(clamp(8+v/128,0,15));};
            features[10]=band(x[0])+16*band(x[4]);
            features[11]=band(x[1])+16*band(x[5]);
            features[12]=((rows[1]^rows[2])>>8)&255;
            features[13]=(rows[0]&7)+8*((rows[1]>>11)&7)+64*((rows[2]>>12)&3);
            features[14]=rotate(features[7]);
            features[15]=column;
            features[16]=(rows[1]>>5)&255;
            features[17]=(rows[1]>>11)&255;
            // Multi-scale, overlapping views of nearby strokes.
            for(int i=0;i<4;i++){
                features[18+i]=((rows[i+1]>>10)&15)+16*((rows[i+2]>>10)&15);
                features[22+i]=((rows[i+1]>>11)&3)+4*((rows[i+2]>>11)&3)
                               +16*((rows[i+3]>>11)&3)+64*((rows[i+4]>>11)&3);
            }
            // Eight orthogonal columns plus overlapping flanks. Preserve
            // the original 26 seed tables for all previous selectors.
            if(wide)for(int j=0;j<8;j++){
                U v=0;
                for(int r=1;r<=8;r++)v=v*2+((rows[r]>>(8+j))&1);
                features[26+j]=v;
                features[34+j]=(rows[j+1]>>4)&255;
                features[42+j]=(rows[j+1]>>12)&255;
            }
            used=wide?F:mode>=48?26:10;
            shift=mode>=48?11:9;
            if(used>=26&&!paired)pairTables();
            fill_n(hidden,H,0);
            for(int j=0;j<used;j++)if(!paired||j!=7)for(int i=0;i<H;i++)hidden[i]+=w[j][features[j]][i];
            int sum=0;
            for(int i=0;i<H;i++)sum+=(i&1?1:-1)*clamp(hidden[i],0,8192);
            return clamp(sum/128,-2048,2048);
        }
        void update(int error){
            int step=rounded(error,shift);
            for(int i=0;i<H;i++)
                hidden[i]=(hidden[i]>0&&hidden[i]<8192)?(i&1?step:-step):0;
            for(int j=0;j<used;j++)if(!paired||(j!=7&&j!=14))for(int i=0;i<H;i++){
                int &v=w[j][features[j]][i];
                v=clamp(v+hidden[i],-8192,8192);
            }
            if(paired)for(int i=0;i<H;i++){
                int &a=w[7][features[7]][i], &sum=w[14][features[14]][i];
                int b=sum-a;
                a=clamp(a+hidden[i],-8192,8192);
                sum=a+clamp(b+hidden[i],-8192,8192);
            }
        }
    };
    Network net;
    // Two receptive fields share a ring of labelled causal patches.
    struct Sample { W local,wide; U bit; };
    struct Ring {
        Sample items[256];
        U pos=0, count=0;
    };
    vector<unique_ptr<Ring>> rings=vector<unique_ptr<Ring>>(2048);
    Ring *current=nullptr;
    Sample pending{};
    void patch(U *rows,U basic,int *x){
        current=nullptr;
        if(!basic||basic==2047)return;
        auto &ptr=rings[basic];
        if(!ptr)ptr=make_unique<Ring>();
        current=ptr.get();
        W local=rows[0]&15,wide=rows[0]&255;
        for(int j=1;j<=6;j++){
            local=local*512+((rows[j]>>8)&511);
            if(j<=4)wide=wide*8192+((rows[j]>>6)&8191);
        }
        pending={local,wide,0};
        U sums[2][2]={{1,1},{1,1}};
        int best[2][2]={{32,32},{32,32}};
        for(U j=0;j<current->count;j++){
            auto &s=current->items[j];
            int d[2]={__builtin_popcountll(s.local^local),__builtin_popcountll(s.wide^wide)};
            for(int t=0;t<2;t++){
                sums[t][s.bit]+=(1u<<16)>>min(d[t],17);
                best[t][s.bit]=min(best[t][s.bit],d[t]);
            }
        }
        for(int t=0;t<2;t++){
            x[2*t]=16*(image::Dictionary::lg(sums[t][1])-image::Dictionary::lg(sums[t][0]));
            x[2*t+1]=128*(best[t][0]-best[t][1]);
        }
    }
    void remember(U bit){
        if(!current)return;
        pending.bit=bit;
        current->items[current->pos++%256]=pending;
        current->count=min(256u,current->count+1);
    }
    static constexpr int N=2*extendedContexts+15+SpatialExperts::features+PartialShapes::features, M=12;
    static constexpr int size=N+Contour::F;
    int inputs=N;
    bool slowMixer=false;
    using Row=array<int,size>;
    vector<Row> experts=vector<Row>(4096);
    int combine[321][M]{};
    // Higher-precision modes keep four extra fractional weight bits.
    const int precision,limit;
    explicit Pixel(bool precise):precision(precise?16:12),limit(1<<precision){
        for(int &v:combine[0])v=limit/M;
    }
    static int rounded(int64_t x,int shift){
        return (x+(x<0?-1:1)*(1LL<<(shift-1)))/(1LL<<shift);
    }
    template<bool dec> U predict(int *x, U input, AC &ac, int *sigmoid,
            U l,U a,U b,U c,U length,U height,U previous,U near,U fine,U shape,U mode,SpatialExperts *extra,int &forecast,bool partial,Credit *credit,U pos){
        auto runs=[&](int offset){
            U count=0;
            for(U r:{b,c}){
                if(((r^a)>>offset)&1)break;
                count++;
            }
            return count;
        };
        U ink=__builtin_popcount((a>>6)&4095)+__builtin_popcount((b>>6)&4095)+__builtin_popcount((c>>6)&4095);
        U triple=runs(11)+3*runs(13)+9*min(height,7u);
        U idx[M]={0,1+near,33+fine,1100+length+32*(l&1),1200+height+32*((a>>12)&1),
            1300+shape,1900+ink,2000+triple,2100+(l&63)+64*((a>>11)&3),
            2400+min(length,15u)+16*min(previous,15u),2700+((a>>9)&127),
            2900+(l&1)+2*((a>>11)&7)+16*((b>>11)&7)};
        // Condition the final weights on agreement, disagreement and abstention.
        U context=0;
        if(mode>=48){
            auto sign=[](int v){return v>0?1u:v<0?2u:0u;};
            context=33+near+32*(3*sign(x[N-5])+sign(x[N-9]));
        }
        int out[M];
        int64_t sum=0;
        for(int j=0;j<M;j++){
            auto &w=experts[idx[j]];
            int64_t s=0;
            for(int k=0;k<inputs;k++)s+=int64_t(w[k])*x[k];
            out[j]=clamp(rounded(s,precision),-2304,2304);
            sum+=(combine[0][j]+combine[near+1][j]+(context?combine[context][j]:0))*out[j];
        }
        int z=clamp(rounded(sum,precision),-4096,4096);
        // Keep the mixer gradient independent of secondary calibration.
        int q=sigmoid[4096+z];
        if(extra)z=extra->correct(z,near,fine,shape,ink,length,height,a,b);
        forecast=sigmoid[4096+z];
        // Re-evaluate only the final mixer. Restore its calibration knots
        // before training, and keep the original forecast for error history.
        int coded=forecast, without[M];
        bool active=credit!=nullptr;
#ifdef CREDIT_TRACE
        active=true;
        traceRecord.p[0]=forecast;
        traceRecord.near=near;
#endif
        if(active){
            auto bounds=minmax_element(out,out+M);
            active=*bounds.first<0&&*bounds.second>0;
            if(active){
                for(int j=0;j<M;j++){
                    int w=combine[0][j]+combine[near+1][j]+combine[context][j];
                    int alt=clamp(rounded(sum-int64_t(w)*out[j],precision),-4096,4096);
                    without[j]=sigmoid[4096+extra->correct(alt,near,fine,shape,ink,length,height,a,b)];
                }
                extra->correct(clamp(rounded(sum,precision),-4096,4096),near,fine,shape,ink,length,height,a,b);
#ifdef CREDIT_TRACE
                traceRecord.conflict=1;
                copy_n(without,M,traceRecord.p+9);
#endif
                if(credit)coded=credit->predict(forecast,without,near,pos);
            }
        }
        U y=ac.code<dec>(U(coded)<<14,input);
        if(active&&credit)credit->learn(coded,without,near,pos,y);
        if(extra)extra->finish(y,forecast);
        net.update(int(y)*65536-sigmoid[4096+x[N-1]]);
        // Correlated votes enter the same gradient. Halve its step for
        // the larger bank, keeping existing packet arithmetic unchanged.
        const int shift=partial?17:mode>=40?16:(mode&4)?18:19;
        // The shared final mixer sees all twelve correlated outputs.
        const int mixShift=slowMixer?21:partial?20:mode>=40?17:22;
        for(int j=0;j<M;j++){
            int err=int(y)*65536-sigmoid[4096+out[j]];
            auto &w=experts[idx[j]];
            for(int k=0;k<inputs;k++){
                int v=err*x[k];
                int step=rounded(v,shift);
                w[k]=clamp(w[k]+step,-limit,limit);
            }
            int e=(int(y)*65536-q)*out[j];
            if(context)combine[context][j]=clamp(combine[context][j]+rounded(e,mixShift),-limit,limit);
            for(U z:{0u,near+1})combine[z][j]=clamp(combine[z][j]+rounded(e,mixShift),-limit,limit);
        }
        return y;
    }
};
