#include "codec.h"
#include "joint_src/image_patch.h"

// Rank byte-aligned factors by XOR distance. Break harmonics with a
// conditional entropy screen on the left and three preceding-row pixels.
static U discover(const vector<B>& data) {
    const U n=data.size();
    vector<pair<double,U>> scores;
    for(U w=2;w<=min(8192u,n/8);w++)if(n%w==0){
        U diff=0,samples=0;
        for(U j=w;j<n;j+=1+n/32768){
            diff+=__builtin_popcount(data[j]^data[j-w]);
            samples++;
        }
        scores.emplace_back(double(diff)/samples,w);
    }
    sort(scores.begin(),scores.end());
    if(scores.empty())return 0;
    size_t examined=0;
    pair<double,U> best{1e100,0};
    auto bit=[&](U i){return (data[i/8]>>(7-i%8))&1;};
    for(auto [distance,w]:scores){
        if(++examined>4 && distance>scores.front().first*1.4+0.01)break;
        U counts[16][2]{};
        for(U i=1+8*w;i<n*8;i+=1+n/32768){
            U a=i-8*w;
            U key=bit(i-1)*8+bit(a-1)*4+bit(a)*2+bit(a+1);
            counts[key][bit(i)]++;
        }
        double cost=w*8;
        for(auto &r:counts)for(U x:r)if(x)cost+=x*log2(double(r[0]+r[1])/x)*(1+n/32768);
        cerr<<"width "<<w<<" xor "<<distance<<" bits "<<cost<<"\n";
        best=min(best,{cost,w});
    }
    return best.second;
}

struct Pair { B count[2]{}; };
static constexpr int extendedContexts=80;
#include "spatial_experts.h"
#include "partial_shapes.h"
#include "contour.h"
#include "credit.h"
#ifdef CREDIT_TRACE
struct Record {int y,raw[8],near,run,ht,conflict,p[21];} traceRecord;
static FILE *traceFile;
#endif
#include "pixel.h"
#include "symbols.h"
struct Spatial {

    int logit[256],sigmoid[8193];
    Spatial(){
        // Integer base-2 log and inverse. No libm dependency on replay.
        int index=0;
        W value=1u<<24;
        for(int i=0;i<=4096;i++){
            while(index<256 && value>=(W(8*index+1)<<24))logit[index++]=i;
            int q=clamp(int((value*65536)/(value+(1u<<24))),1,65535);
            sigmoid[4096+i]=q;
            sigmoid[4096-i]=65536-q;
            if(value<(1ull<<44))value+=(value*5694+524288)>>20;
        }
    }
    template<bool dec,int K,class Fragments=PartialShapes> void process(vector<B>& raw,U w,U mode,AC& ac){
        const bool wide=mode==120||mode==124;
        const int features=mode==121?48:mode>=122?Contour::F:0;
        auto contour=features?make_unique<Contour>(features):nullptr;
        if(mode>=120)mode=mode==123?114:101;
        unique_ptr<Credit> credit;
        if(mode>=110){
            static constexpr int masks[]={1,2,4,8,16,31}, rates[]={64,16,4,64,64,16};
            credit=make_unique<Credit>(masks[mode-110],rates[mode-110],8*w);
            mode=101;
        }
        auto partial=mode==101?make_unique<Fragments>():nullptr;
        if(partial)mode=95;
        U confidence=mode>=97?mode-96:0;
        if(confidence)mode=95;
        auto extra=mode>=64?make_unique<SpatialExperts>(mode-64):nullptr;
        if(extra)mode=49; // Identical geometry, warp and network for all six trials.
        auto pixel=K==extendedContexts?make_unique<Pixel>(mode>=40):nullptr;
        if(pixel){
            pixel->inputs+=features;
            pixel->net.wide=wide;
            pixel->slowMixer=wide&&!features;
        }
        vector<Pair> memory(K<<17);
        vector<array<int,K+2>> weights(pixel?0:4096);
        U n=raw.size()*8, stride=w*8;
        auto symbols=(mode>=48 || (mode>=40 && !(mode&4)))?make_unique<Symbols>(stride,mode):nullptr;
        vector<B> bits(n+9*stride+64);
        B *p=bits.data()+9*stride+32;
        const B *origin=p;
        U rows[9]{};
        U flat[2]{},run=0;
        vector<U> verticalRun(stride);
        vector<U> last(1<<18);
        U streak=0,previous=0;
        image::Dictionary patches(true);
        U calibration[32][129][2]{};
        for(U i=0;i<n;i++,p++){
            if(symbols&&i&&i%stride==0)symbols->scan(p-stride,i/stride-1);
            for(int r=1;r<=8;r++)rows[r]=rows[r]*2+p[12-int(r*stride)];
            U l=rows[0],a=rows[1],b=rows[2],c=rows[3],d=rows[4];
            U pos=(mode&1)?n-1-i/stride*stride-(stride-1-i%stride):i;
            if(mode&2)pos=pos/stride*stride+stride-1-pos%stride;
            U input=raw[pos/8]>>(7-pos%8)&1,y;
            int forecast=0;
#ifdef CREDIT_TRACE
            traceRecord={};
#endif
            bool blank=!(l|a|b|c|d|rows[5]|rows[6]|rows[7]|rows[8]);
            if(blank){

                U q=(W(flat[1])*65536+1)/(flat[0]+flat[1]+1);
                y=ac.code<dec>(max(q,1u)<<14,input);
                forecast=q;
#ifdef CREDIT_TRACE
                traceRecord.p[0]=max(q,1u);
#endif
                flat[y]++;
            }else{
                U keys[K]{},column8=0;
                int j=0;
                // Synthesize rectangles with a variable number of previous
                // rows, radius and horizontal displacement.
                for(int radius=1;radius<=5;radius++){
                    U key=l&((1u<<(radius+1))-1);
                    for(int r=1;r<=4;r++){
                        key=key*0x9e3779b1u+((rows[r]>>(12-radius))&((2u<<(2*radius))-1));
                        keys[j++]=key;
                    }
                }
                for(int dir:{-1,1}){
                    U key=l&15;
                    for(int r=1;r<=6;r++){
                        key=key*257+((rows[r]>>(10+dir*r))&31);
                        if(r==2||r==4||r==6)keys[j++]=key;
                    }
                }
                U vertical=0;
                for(int r=1;r<=8;r++)vertical=vertical*8+((rows[r]>>11)&7);
                keys[j++]=vertical;
                keys[j++]=l&65535;
                keys[j++]=(a>>4)&65535;
                keys[j++]=(l&255)+256*((a>>4)&65535);
                keys[j++]=(a>>4)^((b>>4)*65537);
                keys[j++]=(l&7)+8*((a>>11)&7)+64*((b>>11)&7);

                U length=min(31u,run),height=min(31u,verticalRun[i%stride]);
                U basic=(l&7)+8*((a>>10)&31)+256*((b>>11)&7);
                keys[j++]=basic+2048*length;
                keys[j++]=basic+2048*height;
                keys[j++]=length+32*height+1024*(l&3)+4096*((a>>11)&7);
                keys[j++]=(l&31)+32*((a>>9)&127)+4096*((b>>10)&31);
                keys[j++]=(l&63)+64*((a>>8)&511);
                keys[j++]=basic+2048*((c>>11)&7);
                for(int r=1;r<=4;r++){
                    U t=l&15;
                    for(int z=1;z<=r;z++)t=t*8191+((rows[z]>>6)&8191);
                    keys[j++]=t;
                }
                keys[j++]=(l&15)+16*((a>>12)&15)+256*((b>>12)&15)+4096*((c>>12)&15);
                keys[j++]=(l&15)+16*((a>>9)&15)+256*((b>>9)&15)+4096*((c>>9)&15);
                keys[j++]=basic+2048*(__builtin_popcount(a)+__builtin_popcount(b));
                keys[j++]=basic+2048*(__builtin_popcount(l));
                keys[j++]=basic+2048*(__builtin_popcount(vertical));
                U &at=last[(keys[40]*0x9e3779b9u)>>14];
                U guess=at?bits[at]:0;
                keys[j++]=basic+2048*(guess+2*min(streak,15u));
                at=U(p-bits.data());
                U near=(l&3)+4*((a>>11)&7);
                U fine=near+32*((b>>11)&7)+256*((l>>2)&3);
                // Quantize run endpoints relative to transitions in the reference line.
                U ref=(a^(a>>1))&0x1ffffff;
                U forward=ref&4095,back=ref>>12;
                U end=forward?31-__builtin_clz(forward):0;
                U start=back?__builtin_ctz(back):15;
                U shape=end+16*start+256*(l&1);
                keys[9]=shape+512*length;
                keys[13]=shape+512*min(previous,31u);
                keys[17]=shape+512*near;
                keys[19]=shape+512*height;
                keys[28]=basic+2048*min(previous,31u);
                if constexpr(K==extendedContexts){
                    // Track same-colour paths from the last decoded scan lines.
                    U paths[7]{};
                    for(int slope=-3;slope<=3;slope++){
                        U column=0;
                        for(int r=1;r<=8;r++)
                            column=2*column+((rows[r]>>(12+(slope*r)/2))&1);
                        paths[3+slope]=column;
                        keys[j++]=column+256*(l&15)+4096*((a>>10)&31);
                        U changes=column^((column<<1)|(l&1));
                        keys[j++]=basic+2048*__builtin_clz((changes<<24)|1u);
                    }
                    column8=paths[3];
                    for(int t=0;t<5;t++)
                        keys[j++]=(paths[t]<<16)+(paths[t+2]<<8)+paths[3]+(l&7)*16777216;
                    U dilate=a|b|c,erode=a&b&c;
                    for(auto row:{dilate,erode,(a&b)|(b&c)|(a&c)}){
                        keys[j++]=basic+2048*((row>>8)&511);
                        keys[j++]=(l&63)+64*((row>>6)&8191);
                    }
                    keys[j++]=basic+2048*((a^b)>>9&127);
                    keys[j++]=basic+2048*((b^c)>>9&127);
                    keys[j++]=basic+2048*min(15u,length)+32768*min(height,15u);
                    keys[j++]=(l&3)+4*((a>>11)&7)+32*min(previous,15u)+512*length;
                    keys[j++]=shape+512*((b>>9)&127);
                    keys[j++]=basic+2048*__builtin_popcount((a^b)&0x1fffff);
                    keys[j++]=basic+2048*__builtin_popcount((a^c)&0x1fffff);
                }
                U banks[]={0,1+near,33+fine,1100+length+32*(near&15),1700+height+32*(near&15),2300+shape};
                int x[Pixel::size]{},sum=0;
                Pair *cells[K];
                for(int k=0;k<K;k++){
                    U h=keys[k]*0x85ebca6bu;
                    auto &v=memory[(k<<17)+(h>>15)];
                    cells[k]=&v;
                    x[k]=logit[v.count[1]]-logit[v.count[0]];
                    if constexpr(K==extendedContexts){
                        int d=int(v.count[1])-v.count[0];
                        x[K+2+k]=256*d/(v.count[1]+v.count[0]+1);
                    }else for(auto bank:banks)sum+=x[k]*weights[bank][k];
                }
                int vote=0,gap=0;
                auto strip=[&](U lag){return (rows[(lag+8)/stride]>>5)&65535;};
                bool active=patches.predict(strip,stride,l,strip(stride-8),strip(2*stride-8),vote,gap);
                x[K]=clamp(vote*16,-2048,2048);
                x[K+1]=clamp(gap*64,-2048,2048);
                if constexpr(K==extendedContexts){
                    pixel->patch(rows,basic,x+2*K+2);
                    if(symbols)symbols->features(i%stride,l,x+Pixel::N-9);
                    int *v=x+Pixel::N-9;
                    if(confidence&&v[0]&&v[4]){
                        bool agree=(v[0]>0)==(v[4]>0);
                        if(!agree&&confidence<=2)
                            for(int t=0;t<8;t++)if(confidence==2||t%4==0)v[t]/=8;
                        if(confidence==3){
                            v[3]=(v[0]+v[4])/(agree?2:16);
                            v[7]=(v[0]-v[4])/2;
                        }
                    }
                    x[Pixel::N-1]=pixel->net.forward(rows,length,height,v,mode,column8);
                    if(extra)extra->prepare(origin,i,stride,rows,keys,basic,x+2*K+6);
                    if(contour)contour->prepare(rows,basic,near,length,height,previous,x+Pixel::N,logit);
                    if(partial)partial->prepare(rows,i%stride,stride,
                        x+Pixel::N-9-PartialShapes::features,symbols->owner[i%stride]>=0);
                    y=pixel->predict<dec>(x,input,ac,sigmoid,l,a,b,c,length,height,previous,near,fine,shape,mode,extra.get(),forecast,partial!=nullptr,credit.get(),i);
                    if(contour)contour->finish(y);
                    if(partial)partial->finish(y);
                    pixel->remember(y);
                }else{
                    for(auto bank:banks)sum+=x[K]*weights[bank][K]+x[K+1]*weights[bank][K+1];
                    int z=clamp(sum/4096,-4096,4096);
                    int q=sigmoid[4096+z];
                    auto &cal=calibration[near][(z+4096+32)/64];
                    U total=cal[0]+cal[1];
                    if(mode&16) q=clamp(int((W(q)*128+W(cal[1])*65536)/(128+total)),1,65535);
                    y=ac.code<dec>(U(q)<<14,input);
                    if(++cal[y]>=512)for(auto &v:cal)v=(v+1)/2;
                    for(int k=0;k<K+2;k++){
                        int scale=1<<(20+(mode>>2)%4);
                        int product=(int(y)*65536-q)*x[k];
                        int step=(product+(product<0?-scale/2:scale/2))/scale;
                        for(auto bank:banks)weights[bank][k]=clamp(weights[bank][k]+step,-4096,4096);
                    }
                }
                if(active)patches.learn(y);
                streak=y==guess?streak+1:0;
                for(auto cell:cells){
                    auto &v=cell->count;
                    if(v[y]<255)++v[y];
                    if(v[1-y]>5)v[1-y]=3+v[1-y]/2;
                }
            }
            if(y!=(l&1))previous=run;
            run=y==(l&1)?run+1:1;
            auto &v=verticalRun[i%stride];
            v=y==((a>>12)&1)?v+1:1;
#ifdef CREDIT_TRACE
            traceRecord.y=y;
            if(fwrite(&traceRecord,sizeof traceRecord,1,traceFile)!=1)throw runtime_error("trace write");
#endif
            if(extra)extra->observe(origin,i,stride,y,forecast,blank);
            *p=y;
            rows[0]=2*l+y;
            if(dec)raw[pos/8]|=y<<(7-pos%8);
        }
        if(partial)cerr<<"hits "<<partial->hits<<" partial "<<partial->votes
                       <<" additional "<<partial->additional<<" early "<<partial->early
                       <<" detached "<<partial->detached<<" adapted "<<partial->adapted<<"\n";
        if(symbols)cerr<<"symbols "<<symbols->learned<<" votes "<<symbols->votes<<" warped "<<symbols->warped<<"\n";
    }
};

static bool validMode(U mode){
    return mode<=55||mode==65||mode==66||mode==68||mode==72||mode==80||mode==95||(mode>=97&&mode<=99)||mode==101||(mode>=110&&mode<=115)||(mode>=120&&mode<=124);
}

int main(int argc,char**argv)try{
    if(argc<3)return 2;
#ifdef CREDIT_TRACE
    if(string(argv[1])!="c")return 2;
#endif
    string op=argv[1];
    ifstream in(argv[2],ios::binary|ios::ate);
    if(!in||in.tellg()<1||in.tellg()>16*1024*1024)return 2;
    U n=in.tellg();in.seekg(0);
    AC ac;
    vector<B> raw;
    if(op=="d"){
        char sig[4];
        if(n<22||!in.read(sig,4)||memcmp(sig,"SPB1",4))return 2;
        U size=rd(in),w=rd(in),crc=rd(in),mode=in.get();
        if(!size||size>8388608||w<2||w>8192||size%w||!validMode(mode))return 2;
        raw.resize(size);
        ac.b.v.resize(n-17);
        if(!in.read((char*)ac.b.v.data(),n-17))return 2;
        ac.x=ac.b.get(32);
        if(mode>=32)Spatial().process<true,extendedContexts>(raw,w,mode,ac);
        else Spatial().process<true,48>(raw,w,mode,ac);
        ac.check_end();
        if(crc32(0,raw.data(),size)!=crc)return 2;
        cout.write((char*)raw.data(),size);
    }else{
        if(n>8388608)return 2;
        raw.resize(n);
        if(!in.read((char*)raw.data(),n))return 2;
        U w=discover(raw);
        if(op=="detect"){cout<<w;return 0;}
        if(op!="c"||!w||argc!=4)return 2;
        U mode=stoul(argv[3]);
        if(!validMode(mode))return 2;
#ifdef CREDIT_TRACE
        const char *path=getenv("CREDIT_OUTPUT");
        if((mode!=98&&mode!=101)||!path||!(traceFile=fopen(path,"wb")))return 2;
#endif
        if(mode>=32)Spatial().process<false,extendedContexts>(raw,w,mode,ac);
        else Spatial().process<false,48>(raw,w,mode,ac);
#ifdef CREDIT_TRACE
        if(fclose(traceFile))return 2;
#endif
        ac.finish();
        cout.write("SPB1",4);wr(cout,n);wr(cout,w);wr(cout,crc32(0,raw.data(),n));cout.put(mode);
        cout.write((char*)ac.b.v.data(),ac.b.v.size());
    }
    stats();return !cout;
}catch(const exception&){return 2;}
