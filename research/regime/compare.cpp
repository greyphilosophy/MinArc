#include "learner.h"
using namespace study;
// Evaluation only. Transcribe the detector, not the original model.
// All three arms use the same order-one count predictor.
struct Reference {
    double fast=2,slow=2;
    U age=4096,count=0;
    bool observe(double z){
        fast=fast*.96875+z*.03125;
        slow=slow*.998046875+z*.001953125;
        if(age){--age;return false;}
        if(fast>slow+1.85){
            slow=fast;++count;age=4096;
            return true;
        }
        return false;
    }
};
struct Fixed { U count=0;bool observe(double){return false;} };
int main(int argc,char**argv){
    if(argc<3)return 1;
    ifstream file(argv[1]);
    Rule r;
    if(!(file>>r.a>>r.b>>r.sign>>r.threshold>>r.pause)||r.a<=0||r.b<0||
       r.sign < -1||r.sign > 1||!isfinite(r.threshold))return 2;
    // Charge every parameter and a selector. Both controls receive their
    // fixed constants for free. All arms assume the same installed reader.
    static_assert(sizeof(double)==8);
    for(int i=2;i<argc;i++){
        auto data=readfile(argv[i]);
        if(data.empty()||data.size()>10000000)return 3;
        cout<<argv[i]<<endl;
        verify(data,Fixed{},"fixed",1);
        verify(data,Reference{},"reference",1);
        verify(data,Gate{r},"learned",1+4+4+1+8+4);
    }
    stats();
}
