// Experimental encoder only. Do not emit packets with a production selector
// for models that the public decoder cannot reproduce.
#include "codec.h"
#include "joint_src/image_patch.h"
#include "partial_shapes.h"

static string experiment;
struct Ablation : PartialShapes {
    void prepare(const U *rows,U x,U width,int *out,bool covered){
        // Learn the same labels, only suppress evidence to the mixer.
        U gaps=detached;
        PartialShapes::prepare(rows,x,width,out,covered);
        if(experiment=="mixer" || (experiment=="no-gap" && gaps!=detached) ||
            (experiment=="covered" && !covered))
            fill_n(out,features,0);
        if(experiment=="fixed")
            for(int i=2;i<features;i+=3)out[i]=0;
    }
};

#define main spatial_main
#include "spatial.cpp"
#undef main

int main(int argc,char **argv){
    if(argc!=3)return 2;
    experiment=argv[2];
    if(experiment!="mixer" && experiment!="covered" && experiment!="fixed" &&
       experiment!="full" && experiment!="no-gap")return 2;
    ifstream in(argv[1],ios::binary);
    if(!in)return 2;
    vector<B> raw((istreambuf_iterator<char>(in)),{});
    if(raw.size()<4096 || raw.size()>8388608)return 2;
    U w=discover(raw);
    if(!w)return 2;
    AC ac;
    Spatial().process<false,extendedContexts,Ablation>(raw,w,101,ac);
    ac.finish();
    cout<<experiment<<" "<<ac.b.v.size()<<"\n";
}
