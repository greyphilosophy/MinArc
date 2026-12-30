// Force each trial through the separately built size-optimized decoder.
#include "../core/joint_src/routes.h"
#include "../core/joint_src/adaptive.h"
#include "../core/joint_src/weights.h"

int main(int argc,char **argv){
    require(argc==2);
    tables();
    Bytes raw;
    for(U j=0;j<4096;j++)raw.push_back(j%31==0?hash32(j):j%7);
    auto candidates=calibration::price(raw);
    require(candidates[0]==onlyExpert(raw));
    ofstream src(string(argv[1])+"/raw",ios::binary);
    src.write((char*)raw.data(),raw.size());
    for(int j=0;j<calibration::count;j++){
        auto &packet=candidates[j+1];
        require(packet.size()<raw.size());
        U mode=calibration::first+j;
        ofstream f(string(argv[1])+"/"+to_string(mode),ios::binary);
        f.write("JX01",4);wr(f,raw.size());wr(f,crc32(0,raw.data(),raw.size()));
        f.put(1);wr(f,raw.size());wr(f,0);
        f.put(0);f.put(mode);wr(f,raw.size());wr(f,packet.size());
        f.write((char*)packet.data(),packet.size());
        require(bool(f));
    }
}
