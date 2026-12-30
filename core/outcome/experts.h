// All state is local to one native packet. Input is the previously decoded prefix.
enum Feature { PERIOD=1, GROUPS=2, RECURRENT=4, NUMERIC=8, STORED=16 };
#ifdef MINARC_SWITCH_ELF
static constexpr int mask=NUMERIC;
#else
static int mask;
#endif
static int scaled(int x,int s){return (x+(1<<(s-1)))>>s;}
static void moveWeight(int& w,int delta){ w=clamp(w+delta,-65536,65536); }

// The first level fits separate contiguous, skip, lexical, match and
// one-sided predictions. The second level learns context-specific corrections.
struct Hierarchy {
    int inner[8][48]={},outer[256][5]={},votes[5],out[5],bucket;
    static int family(int j){return j<8?0:j<14?1:j<23?2:j==23?3:4;}
    int forecast(int* x,int k,int depth,bool active,bool spatial){
        int d[5]={};bucket=k+8*depth+64*active+128*spatial;
        for(int j=0;j<48;j++)d[family(j)]+=x[j]*inner[k][j];
        int total=0;
        for(int t=0;t<5;t++){
            int r=clamp(d[t]>>12,-4096,4096);
            out[t]=prob[4096+r];votes[t]=r>>4;
            total+=votes[t]*outer[bucket][t];
        }
        return total>>12;
    }
    void learn(int* x,int k,int target,int err){
        for(int t=0;t<5;t++)moveWeight(outer[bucket][t],scaled(err*votes[t],14));
        for(int j=0;j<48;j++)moveWeight(inner[k][j],scaled((target-out[family(j)])*x[j],14));
    }
};
// Eight recurrent units with clipped linear activation, trained online with
// one-step truncated gradients. The output is a residual in log-odds space.
struct Net {
    int emb[256][8]={},recur[8][8]={},output[256][8]={};
    int h[8]={},old[8]={},grad[8]={}; U token=0;
    Net(){
        for(U i=0;i<256;i++)for(U j=0;j<8;j++)
            emb[i][j]=int(hash32(i*8+j)&1023)-512;
        for(int j=0;j<8;j++)recur[j][j]=512;
    }
    void advance(U a){
        token=a;copy(h,h+8,old);
        for(int j=0;j<8;j++){
            int s=0;for(int l=0;l<8;l++)s+=recur[j][l]*old[l];
            h[j]=clamp(emb[a][j]+scaled(s,10),-1024,1024);grad[j]=0;
        }
    }
    int forecast(int pre){
        int s=0;for(int j=0;j<8;j++)s+=output[pre][j]*h[j];
        return clamp(s>>10,-2048,2048);
    }
    void learn(int pre,int k,int err){
        for(int j=0;j<8;j++){
            int &w=output[pre][j];
            grad[j]+=scaled(err*w,16);
            w=clamp(w+scaled(err*h[j],23),-2048,2048);
            if(k==7 && abs(h[j])<1024){
                int &e=emb[token][j];e=clamp(e+scaled(grad[j],4),-1536,1536);
                for(int l=0;l<8;l++){
                    int &v=recur[j][l];
                    v=clamp(v+scaled(grad[j]*old[l],17),-1024,1024);
                }
            }
        }
    }
};
// Eight extrapolations over four byte lanes with online error-controlled weights.
struct Numeric {
    U prediction[8]; int w[128][8]={},x[8],bucket;
    void start(const B*p,int stride){
        int step[]={1,2,4,stride?stride:8};
        for(int j=0;j<4;j++){
            int t=step[j],a=p[-t],b=p[-2*t],c=p[-3*t];
            prediction[2*j]=(2*a-b)&255;
            prediction[2*j+1]=(3*a-3*b+c)&255;
        }
    }
    int forecast(int k,U pre,U i,bool spatial){
        bucket=k+8*(i&7)+64*spatial;
        int d=0;for(int j=0;j<8;j++){
            U v=prediction[j];
            x[j]=((256+v)>>(8-k))!=pre?0:((v>>(7-k))&1)?32:-32;
            d+=w[bucket][j]*x[j];
        }
        return d>>12;
    }
    void learn(int err){for(int j=0;j<8;j++)moveWeight(w[bucket][j],scaled(err*x[j],13));}
};
