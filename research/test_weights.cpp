// Force each trial through the separately built size-optimized decoder.
#include "../core/joint_src/routes.h"
#include "../core/joint_src/adaptive.h"
#include "../core/joint_src/weights.h"

int main(int argc,char **argv){
    require(argc==2);
    tables();
    Bytes raw;
    for(U j=0;j<5120;j++)raw.push_back(j%31==0?hash32(j):j%7);
    auto search=make_unique<calibration::Discovery>();
    auto candidates=calibration::price(raw,search.get());
    require(search->ready);
    require(search->finalists[0].m.program.ops!=search->finalists[1].m.program.ops);
    for(auto &t:search->finalists)
        require(any_of(t.m.program.ops.begin(),t.m.program.ops.end(),[](B op){
            return op!=2 && op!=7;
        }));
    for(U cfg=0;cfg<256;cfg++){
        Bytes b={255,255,B(cfg),15,0,1,6,7};
        require(calibration::Program::parse(b).save()==b);
    }
    require(candidates[0]==onlyExpert(raw));
    ofstream src(string(argv[1])+"/raw",ios::binary);
    src.write((char*)raw.data(),raw.size());
    for(int j=0;j<calibration::count+2;j++){
        bool custom=j>=calibration::count;
        auto packet=custom?search->finalists[j-calibration::count].packet():candidates[j+1];
        require(packet.size()<raw.size());
        U mode=calibration::first+j;
        ofstream f(string(argv[1])+"/"+to_string(mode),ios::binary);
        f.write("JX01",4);wr(f,raw.size());wr(f,crc32(0,raw.data(),raw.size()));
        f.put(1);wr(f,raw.size());wr(f,0);
        f.put(0);f.put(custom?calibration::discoveryMode:mode);wr(f,raw.size());wr(f,packet.size());
        f.write((char*)packet.data(),packet.size());
        require(bool(f));
    }
}
