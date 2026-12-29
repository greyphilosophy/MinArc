#include "codec.h"
// OCM1: all context state and mixer weights restart at the member boundary.
struct Cell {
    uint16_t tag;
    B count[2];
    void update(int bit) {
        B &yes=count[bit], &no=count[1-bit];
        if(yes<255) ++yes;
        if(no>5) no=3+no/2;
    }
};
constexpr int N=24;
struct Mixer { int w[N]={}; };
static Mixer weights[640];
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
template<bool decode> void process(vector<B>& data, AC& ac){
    vector<Cell> cells(1<<25);
    vector<U> last(1<<21);
    U word=0,prev=0,older=0,classes=0,fold=0,col=0,match=0,len=0;
    for(U i=pad;i<data.size();i++){
        const B *p=data.data()+i;
        U a=p[-1],b=p[-2],c=p[-3],d=p[-4],u=a|32;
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
        for(int j=0;j<N-1;j++)keys[j]=hash32(keys[j]+U(j)*2654435769u);
        U pre=1;
        for(int k=0;k<8;k++){
            int x[N]; Cell* rows[N-1];int depth=0;
            for(int j=0;j<N-1;j++){
                U id=keys[j]+pre*0x9e3779b9u;
                Cell &r=cells[id>>7]; rows[j]=&r;
                if(r.tag!=uint16_t(id))r={uint16_t(id),{0,0}};
                x[j]=logs[r.count[1]]-logs[r.count[0]];
                if(j<8&&x[j])depth=j;
            }
            bool active=len&&((256u+data[match])>>(8-k))==pre;
            x[N-1]=active?((data[match]>>(7-k)&1)?1:-1)*(32+logs[len]):0;
            Mixer* g[]={weights+k,weights+8+a,weights+264+pre,weights+520+depth+8*active+16*(classes&3)};
            int sum=0;
            for(auto m:g)for(int j=0;j<N;j++)sum+=m->w[j]*x[j];
            int q=prob[4096+clamp(sum>>12,-4096,4096)];
            #ifdef MINARC_TRACE
            cerr<<q<<"\n";
            #endif
            int bit=ac.code<decode>(U(q)<<14,(data[i]>>(7-k))&1);
            if(decode)data[i]|=bit<<(7-k);
            int err=bit*65536-q;
            for(int j=0;j<N;j++){
                int step=(err*x[j]+8192)>>14;
                for(auto m:g)m->w[j]=clamp(m->w[j]+step,-65536,65536);
            }
            for(auto r:rows)r->update(bit);
            pre=2*pre+bit;
        }
    }
}
int main(int argc,char**argv){
    if(argc!=3)return 2;
    ifstream in(argv[2],ios::binary|ios::ate);
    if(!in||in.tellg()<1||in.tellg()>67108876)return 2;
    U size=in.tellg();in.seekg(0);tables();AC ac;
    if(string(argv[1])=="c"){
        vector<B> v(pad+size);
        if(!in.read((char*)v.data()+pad,size))return 2;
        process<false>(v,ac);ac.finish();
        cout.write("OCM1",4);wr(cout,size);wr(cout,crc32(0,v.data()+pad,size));
        cout.write((char*)ac.b.v.data(),ac.b.v.size());
    }else{
        char sig[4];if(size<17||!in.read(sig,4)||memcmp(sig,"OCM1",4))return 2;
        U n=rd(in),crc=rd(in);if(!n||n>67108864)return 2;
        vector<B> v(pad+n);ac.b.v.resize(size-12);
        if(!in.read((char*)ac.b.v.data(),size-12))return 2;
        ac.x=ac.b.get(32);process<true>(v,ac);ac.check_end();
        if(crc32(0,v.data()+pad,n)!=crc)return 2;
        cout.write((char*)v.data()+pad,n);
    }
    cout.flush();stats();return !cout;
}
