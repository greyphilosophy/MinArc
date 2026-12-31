// Build from the repository root with the same floating point settings as joint.
#include "../core/joint_src/routes.h"
#include <cassert>

int main(){
    tables();
    Bytes v;
    for(int i=0;i<32;i++){
        for(int j=0;j<256;j++)v.push_back(j);
        v.insert(v.end(),{13,10,32,32,27,27,65,90});
    }
    for(U r=4;r<=6;r++)assert(transform(transform(v,r,false),r,true)==v);
    auto a=predictAll(v);
    assert(a[1]==ppmCodec(v,v.size(),false));
    for(U m=0;m<3;m++)assert(decodeStream(a[m],v.size(),m)==v);
    Bytes nums;
    for(int i=0;i<4096;i++){
        U word=fields::unrank(i%400+1);
        for(int k=24;k>=0;k-=8)nums.push_back(word>>k);
    }
    assert(detect(nums).front().width==1);
    for(U r=1;r<=3;r++)assert(transform(transform(nums,r,false),r,true)==nums);
    for(U width:{8u,43u,1024u}){
        Bytes page(v.begin(),v.begin()+width*7),original=page;
        Bytes packet,restored(page.size()),empty;
        writePage::raster::run(page.data(),page.size(),width,nullptr,nullptr,packet);
        readPage::raster::run(restored.data(),page.size(),width,packet.data(),
                              packet.data()+packet.size(),empty);
        assert(restored==original);
    }
}
