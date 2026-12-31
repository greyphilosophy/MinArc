// Replay new proposals over the frozen mode-8 trajectory.
#define FIT_REPLAY
#include "../core/joint.cpp"
int main(int argc,char **argv){
    require(argc==2);
    ifstream f(argv[1],ios::binary|ios::ate);
    require(f && f.tellg()>0 && f.tellg()<=1<<28 && f.tellg()%32==0);
    vector<calibration::Event> data(size_t(f.tellg())/4);f.seekg(0);
    require(bool(f.read((char*)data.data(),data.size()*4)));
    calibration::dynamics::optimize(data,[&](U mode,Bytes packet){
        cout.put(mode);wr(cout,packet.size());
        cout.write((char*)packet.data(),packet.size());cout.flush();
        require(bool(cout));
    });
    stats();
}
