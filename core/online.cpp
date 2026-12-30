#include "codec.h"
#include "online_model.h"
#ifdef GLN_CONTEXT
static const char magic[] = {"GLC" GLN_ID};
#else
static const char magic[] = "OCM1";
#endif
template<bool decode> void process(vector<B>& data, AC& ac){
    vector<Cell> cells(1<<25);
    vector<U> last(1<<21);
    online_model<decode>(data,ac,cells,last);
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
        cout.write(magic,4);wr(cout,size);wr(cout,crc32(0,v.data()+pad,size));
        cout.write((char*)ac.b.v.data(),ac.b.v.size());
    }else{
        char sig[4];if(size<17||!in.read(sig,4)||memcmp(sig,magic,4))return 2;
        U n=rd(in),crc=rd(in);if(!n||n>67108864)return 2;
        vector<B> v(pad+n);ac.b.v.resize(size-12);
        if(!in.read((char*)ac.b.v.data(),size-12))return 2;
        ac.x=ac.b.get(32);process<true>(v,ac);ac.check_end();
        if(crc32(0,v.data()+pad,n)!=crc)return 2;
        cout.write((char*)v.data()+pad,n);
    }
    cout.flush();stats();return !cout;
}
