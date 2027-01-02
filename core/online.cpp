#include "codec.h"
#include "online_model.h"
#ifdef GLN_CONTEXT
static const char magic[] = {"GLC" GLN_ID};
#else
static const char magic[] = "OCM1";
#endif
#include "general_experts.h"
#include "forest.h"
#include "online_apm.h"
template<bool decode> void process(vector<B>& data, AC& ac,bool enhanced=false,AC* trial=nullptr,bool paq=false,bool forest=false,bool apm=false){
    vector<Cell> cells(1<<25);
    vector<U> last(1<<21);
#ifndef GLN_CONTEXT
    if(apm){
        online_apm_model<decode>(data,ac,cells,last);
        return;
    }
#else
    (void)apm;
#endif
    if(forest){
        auto context=make_unique<Forest>();
        online_model<decode>(data,ac,cells,last,context.get(),trial);
        return;
    }
    if(paq){
        auto context=make_unique<PaqContexts>();
        online_model<decode>(data,ac,cells,last,context.get(),trial);
        return;
    }
    auto expert=enhanced?make_unique<Experts>():nullptr;
    online_model<decode>(data,ac,cells,last,expert.get(),trial);
}
int main(int argc,char**argv){
    bool pair=argc==4&&string(argv[1])=="pair";
    if(argc!=3&&!pair)return 2;
    ifstream in(argv[2],ios::binary|ios::ate);
    if(!in||in.tellg()<1||in.tellg()>67108876)return 2;
    U size=in.tellg();in.seekg(0);tables();AC ac;
    bool forest=string(argv[1])=="forest";
    bool paq=forest||string(argv[1])=="paq";
    bool apm=string(argv[1])=="apm";
#ifdef GLN_CONTEXT
    if(apm)return 2;
#endif
    if(apm||paq||pair||string(argv[1])=="c"){
        vector<B> v(pad+size);
        if(!in.read((char*)v.data()+pad,size))return 2;
        AC alt;
        process<false>(v,ac,pair,(pair||paq)?&alt:nullptr,paq,forest,apm);
        if(paq)ac=move(alt);
        ac.finish();
        if(pair){
            alt.finish();
            ofstream f(argv[3],ios::binary);
            f.write("OCX1",4);wr(f,size);wr(f,crc32(0,v.data()+pad,size));
            f.write((char*)alt.b.v.data(),alt.b.v.size());
            f.close();if(!f)return 2;
        }
        cout.write(apm?"OCA1":forest?"OCF2":paq?"OCP1":magic,4);wr(cout,size);wr(cout,crc32(0,v.data()+pad,size));
        cout.write((char*)ac.b.v.data(),ac.b.v.size());
    }else{
        char sig[4];
        bool ok=size>=17&&in.read(sig,4)&&(!memcmp(sig,magic,4)||!memcmp(sig,"OCX1",4)||!memcmp(sig,"OCP1",4)||!memcmp(sig,"OCF2",4)
#ifndef GLN_CONTEXT
            ||!memcmp(sig,"OCA1",4)
#endif
        );
        if(!ok)return 2;
        U n=rd(in),crc=rd(in);if(!n||n>67108864)return 2;
        vector<B> v(pad+n);ac.b.v.resize(size-12);
        if(!in.read((char*)ac.b.v.data(),size-12))return 2;
        ac.x=ac.b.get(32);process<true>(v,ac,!memcmp(sig,"OCX1",4),nullptr,!memcmp(sig,"OCP1",4),!memcmp(sig,"OCF2",4),!memcmp(sig,"OCA1",4));ac.check_end();
        if(crc32(0,v.data()+pad,n)!=crc)return 2;
        cout.write((char*)v.data()+pad,n);
    }
    cout.flush();stats();return !cout;
}
