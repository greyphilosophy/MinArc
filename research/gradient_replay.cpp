// Benchmark a captured mode-8 trajectory without fitting the base twice.
#define FIT_REPLAY
#include "../core/joint.cpp"
int main(int argc,char **argv){
    require(argc==2);
    ifstream f(argv[1],ios::binary|ios::ate);
    require(f && f.tellg()>0 && f.tellg()<=1<<28 && f.tellg()%32==0);
    vector<calibration::Event> events(size_t(f.tellg())/4);f.seekg(0);
    require(bool(f.read((char*)events.data(),events.size()*4)));
    Offer best{0,3,U(events.size()/8),Bytes(events.size()/8)};
    calibration::gradient::optimize(events,[&](Bytes packet){
        best.consider(0,calibration::gradient::mode,events.size()/8,move(packet));
    });
    cout.put(best.mode);cout.write((char*)best.data.data(),best.data.size());
    cout.flush();require(bool(cout));stats();
}
