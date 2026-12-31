#include "../core/joint_src/routes.h"
#include "../core/joint_src/adaptive.h"
#include <cassert>

// Also emit a forced route 7 packet for a separate production reader.
int main(){
    tables();
    Bytes data;
    for(int j=0;j<320;j++){
        string word="word";
        word+=char('a'+j/26);
        word+=char('a'+j%26);
        for(int k=0;k<3;k++){
            data.insert(data.end(),word.begin(),word.end());
            data.push_back(k==2?27:32);
        }
    }
    for(int i=0;i<256;i++)data.push_back(i);
    auto v=dictionary(data,false,2*data.size());
    assert(v.size()<data.size());
    assert(dictionary(v,true,data.size())==data);
    for(Bytes bad:{Bytes{27},Bytes{27,1},Bytes{27,255}}){
        try{dictionary(bad,true,99);assert(false);}catch(const runtime_error &){}
    }
    mt19937 rng(823);
    for(U i=0;i<100;i++){
        Bytes raw(i*9);
        for(auto &c:raw)c=rng()%2?rng()%256:'a'+rng()%26;
        auto coded=dictionary(raw,false,2*raw.size());
        assert(dictionary(coded,true,raw.size())==raw);
    }
    Bytes region(100001);
    auto spans=refine(region,{{0,1024,0},{1024,41024,100},{41024,45000,0},
                              {45000,85000,100},{85000,100001,0}});
    assert(spans.size()==2 && spans[0].begin==0 && spans[0].width==100);
    assert(spans[0].end%100==0 && spans[1].begin==spans[0].end);
    assert(!spans[1].width && spans[1].end==region.size());
    auto packet=onlyExpert(v);
    assert(packet==predictAll(v)[0]);
    cout.write("JX01",4);wr(cout,data.size());wr(cout,crc32(0,data.data(),data.size()));
    cout.put(1);wr(cout,data.size());wr(cout,0);
    cout.put(7);cout.put(0);wr(cout,v.size());wr(cout,packet.size());
    cout.write((char*)packet.data(),packet.size());
    cerr.write((char*)data.data(),data.size());
}
