// Replay only the new proposals. Pass the six-byte mode-17 winner as the seed.
#define FIT_REPLAY
#include "../core/joint.cpp"
int main(int argc,char **argv){
    require(argc==8);
    ifstream f(argv[1],ios::binary|ios::ate);
    require(f && f.tellg()>0 && f.tellg()<=1<<28 && f.tellg()%32==0);
    vector<calibration::Event> data(size_t(f.tellg())/4);f.seekg(0);
    require(bool(f.read((char*)data.data(),data.size()*4)));
    calibration::gradient::Rates seed;
    for(U i=0;i<6;i++){
        U n=stoul(argv[2+i]);require(n<=255);seed[i]=n;
    }
    calibration::geometry::optimize(data,seed,[&](U mode,Bytes packet){
        cout.put(mode);wr(cout,packet.size());
        cout.write((char*)packet.data(),packet.size());cout.flush();
        require(bool(cout));
    });
    stats();
}
