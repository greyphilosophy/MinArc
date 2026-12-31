// Benchmark a captured mode-8 trajectory without fitting the base twice.
#define FIT_REPLAY
#include "../core/joint.cpp"
int main(int argc,char **argv){
    require(argc==2);
    ifstream f(argv[1],ios::binary|ios::ate);
    require(f && f.tellg()>0 && f.tellg()<=1<<28 && f.tellg()%32==0);
    vector<calibration::Event> events(size_t(f.tellg())/4);f.seekg(0);
    require(bool(f.read((char*)events.data(),events.size()*4)));
    AC old;
    for(auto e:events){
        require(e.q()!=0);
        old.code<false>(e.q()<<14,e.y());
    }
    auto incumbent=finish(old);
    ofstream prior(string(argv[1])+".mode8",ios::binary);
    prior.write((char*)incumbent.data(),incumbent.size());prior.close();require(bool(prior));
    Offer best{0,8,U(events.size()/8),move(incumbent)};
    optimizeStreams(best,events);
    cout.put(best.mode);cout.write((char*)best.data.data(),best.data.size());
    cout.flush();require(bool(cout));stats();
}
