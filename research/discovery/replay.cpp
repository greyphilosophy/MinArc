// Decode every stream against the baseline's verified causal forecasts.
// The recorded outcome is checked only after arithmetic decoding.
#include "../../core/codec.h"
#define SEARCH_CALIBRATION
#include "switch_error.h"

int main(int argc,char**argv) {
    if(argc!=2) return 2;
    U width=stoul(argv[1]);
    ifstream decisions("decisions",ios::binary);
    ifstream source("raw",ios::binary);
    vector<B> input(istreambuf_iterator<char>(source),{});
    if(input.empty())return 2;
    vector<array<U,2>> trace(8*input.size());
    if(!decisions.read((char*)trace.data(),trace.size()*8))return 3;
    for(int batch=0;batch<2;batch++){
        ifstream rows(batch?"calibration":"routes");
        for(int r=0;r<(batch?28:6);r++){
            auto start=clock();
            Correction c{};
            if(!(rows>>c.a>>c.b>>c.c>>c.depth))return 4;
            discoveryPrior=16;discoveryLimit=4096;
            if(batch && !(rows>>discoveryPrior>>discoveryLimit))return 5;
            string rest;
            getline(rows,rest);
            string name=string(batch?"tuned":"stream")+to_string(r);
            ifstream stream(name,ios::binary);
            AC ac;
            ac.b.v.assign(istreambuf_iterator<char>(stream),{});
            U choice=4, byte=0;
            for(U i=0;i<trace.size();i++){
                if(i%(width*8)==0){
                    if(i)ac.b.pos-=30;
                    if(!i || ac.b.get())choice=ac.b.get(2);
                    ac.lo=0;ac.hi=~0u;ac.x=ac.b.get(32);
                }
                if(choice!=(trace[i][1]>>1))return 6;
                U b=ac.code<true>(c.predict(trace[i][0]));
                if(b!=(trace[i][1]&1))return 7;
                c.learn(b);
                byte=(byte*2+b)&255;
                if((i&7)==7 && byte!=input[i>>3])return 8;
            }
            ac.b.pos-=30;
            W left=ac.b.v.size()*8-ac.b.pos;
            if(left<32 || left>39 || ac.b.get(32) || ac.b.get(left-32))return 9;
            cout<<name<<" "<<double(clock()-start)/CLOCKS_PER_SEC<<endl;
        }
    }
}
