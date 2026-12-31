#include "../core/joint_src/routes.h"
#include "../core/joint_src/weights.h"
using namespace calibration;
using namespace calibration::gradient;

static double loss(const vector<Event>& events,Vec eta){
    vector<double> weights(slots);
    double sum=0;
    for(auto e:events){
        auto a=indices(e.key(),e.q());
        double m=1;
        for(U j:a)m+=weights.at(j);
        double ratio=clamp(m,.5,2.)*e.q()/(65536-e.q());
        double p=ratio/(1+ratio);
        sum-=log(e.y()?p:1-p);
        for(U i=0;i<gradient::N;i++)
            weights[a[i]]=clamp(weights[a[i]]+eta[i]*(e.y()-p),-.375,.375);
    }
    return sum;
}
int main(int argc,char **argv){
    require(argc==2);tables();
    for(U k=0;k<32768;k++){
        auto a=indices(k,65535);
        for(U j=1;j<gradient::N;j++)require(a[j-1]<a[j] && a[j]<slots);
    }
    vector<Event> data;
    for(U j=0;j<2048;j++){
        U h=hash32(j+17);
        data.push_back({(h&0x80000000u)|((j%19)<<16)|(10000+h%45000)});
    }
    Vec eta{.001,.0002,.0005,.0007,.0008,.0009};
    auto result=sensitivity(data,eta);
    for(U k=0;k<gradient::N;k++){
        double eps=1e-7;
        Vec a=eta,b=eta;a[k]+=eps;b[k]-=eps;
        double g=(loss(data,a)-loss(data,b))/(2*eps);
        require(abs(g-result.g[k])<.0002 && result.f[k]>0);
    }
    Bytes raw;
    for(U j=0;j<4096;j++)raw.push_back(j%11==0?hash32(j):j%19);
    ofstream out(string(argv[1])+"/raw",ios::binary);
    out.write((char*)raw.data(),raw.size());
    vector<Event> events;
    price(raw,nullptr,&events);
    U count=0;
    optimize(events,[&](Bytes buf){
        require(buf.size()<=raw.size());
        ofstream f(string(argv[1])+"/"+to_string(count++),ios::binary);
        f.write("JX01",4);wr(f,raw.size());wr(f,crc32(0,raw.data(),raw.size()));
        f.put(1);wr(f,raw.size());wr(f,0);
        f.put(0);f.put(gradient::mode);wr(f,raw.size());wr(f,buf.size());
        f.write((char*)buf.data(),buf.size());
    });
    require(count>0);
}
