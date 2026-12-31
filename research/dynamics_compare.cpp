// Independent fixed grid and change-detector controls on the identical teacher.
#define FIT_REPLAY
#include "../core/joint.cpp"
using namespace calibration;
using namespace calibration::dynamics;

int main(int argc,char **argv){
    require(argc==3);
    ifstream f(argv[1],ios::binary|ios::ate);
    require(f && f.tellg()>0 && f.tellg()<=1<<28 && f.tellg()%32==0);
    vector<Event> data(size_t(f.tellg())/4);
    f.seekg(0);require(bool(f.read((char*)data.data(),data.size()*4)));
    ifstream candidates(argv[2],ios::binary);
    vector<Term> winner;
    U best=~0u;
    while(candidates.peek()!=EOF){
        require(candidates.get()==65);
        U len=rd(candidates);
        Bytes packet(len);
        require(bool(candidates.read((char*)packet.data(),len)));
        if(len<best){
            best=len;winner.clear();
            for(U i=1;i<=4u*packet.at(0);i+=4)
                winner.push_back({packet.at(i),packet.at(i+1),packet.at(i+2),packet.at(i+3)});
        }
    }
    require(!winner.empty());
    double start=double(clock())/CLOCKS_PER_SEC;
    // Enumeration order is fixed independently of the guided result.
    for(B rate:{32,128,8,64})for(B k=0;k<kinds;k++){
        auto p=encode(data,{{k,rate,rate,0}});
        cout<<"grid "<<int(k)<<" "<<int(rate)<<" "<<p.size()<<" "<<double(clock())/CLOCKS_PER_SEC-start<<endl;
    }
    // Ablate each selected term, fixing the other fitted coefficients.
    for(auto t:winner)cout<<"single "<<U(t[0])<<" "<<encode(data,{t}).size()<<endl;
    auto tied=winner,retained=winner;
    for(auto &r:tied)r[1]=r[2]=(int(r[1])+r[2])/2;
    for(auto &r:retained)r[3]=0;
    cout<<"tied "<<encode(data,tied).size()<<endl;
    cout<<"no_decay "<<encode(data,retained).size()<<endl;
    // Change-detector ablation. Two actions: clear offsets, or temporarily
    // double the update on deterioration. Charge no extra bytes to the controls.
    for(int action=0;action<3;action++){
        Model m; AC ac;
        for(auto t:winner)m.rules.emplace_back(t[0],t[1],t[2],t[3]);
        double fast=0,slow=0,bits=0;
        U cooldown=0,triggers=0,i=0;
        for(auto e:data){
            U p=m.predict(e.q(),e.key());
            ac.code<false>(p<<14,e.y());
            if(action==2 && cooldown)for(auto &r:m.rules)r.rate=min(255u,2*r.rate);
            m.learn(e.y());
            if(!action)continue;
            bits-=log2((e.y()?p:65536-p)/65536.);
            if(++i%8)continue;
            fast+=(bits-fast)/32;slow+=(bits-slow)/512;bits=0;
            if(cooldown)--cooldown;
            else if(fast-slow>1.85){
                ++triggers;cooldown=4096;
                if(action==1)for(auto &r:m.rules)fill(r.state.begin(),r.state.end(),0);
            }
        }
        auto size=finish(ac).size()+1+4*winner.size();
        if(!action)require(size==best);
        cout<<"detector "<<action<<" "<<triggers<<" "<<size<<endl;
    }
    stats();
}
