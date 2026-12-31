// Replay the heavyweight forecast stream using the same dynamics proposals.
// Each block has a fixed causal teacher. The new learner never feeds it.
#define FIT_REPLAY
#include "../core/joint.cpp"
#include "dynamics_interval.h"
using namespace calibration;
int main(){
    vector<Event> events;
    events.reserve(18022496);
    for(U i=0;i<18022496;i++){
        unsigned char row[4];
        require(fread(row,1,4,stdin)==4 && row[1]<128 && row[2]<12 && row[3]<2);
        U q=2*(row[0]+256*row[1])+1;
        U key=((i&7)<<8)|(row[2]<<4);
        events.push_back({q|(key<<16)|(U(row[3])<<31)});
    }
    require(getchar()==EOF);
    unsigned char side[4];
    ifstream f("wrap",ios::binary);
    require(bool(f.read((char*)side,4)));
    auto price=[&](Bytes desc){
        dynamics::Model m;
        auto seed=desc;
        seed.resize(seed.size()+5);
        if(!desc.empty())m.parse(seed);
        Coder ac;
        size_t text=0;
        auto forecast=[&](Event e){
            return desc.empty()?e.q()/2:m.predict(e.q(),e.key())/2;
        };
        for(auto e:events){
            ac.add(forecast(e),e.y());
            if(!desc.empty())m.learn(e.y());
            if(((e.key()>>4)&15)<10)text=ac.data.size();
        }
        string name="main_";
        for(B b:desc)name+=to_string(b)+"_";
        ac.finish(name.c_str());
        m={};
        seed=desc;seed.resize(seed.size()+5);
        if(!desc.empty())m.parse(seed);
        Reader rd;rd.init(name.c_str(),side);
        for(auto e:events){
            require(rd.read(forecast(e))==e.y());
            if(!desc.empty())m.learn(e.y());
        }
        cout<<name<<" "<<text<<" "<<ac.data.size()-text<<" "<<ac.data.size()<<endl;
    };
    price({});
    dynamics::optimize(events,[&](U,Bytes packet){
        packet.resize(1+4*packet[0]);price(packet);
    },false); // first four proposals only, before the General refit
    stats();
}
