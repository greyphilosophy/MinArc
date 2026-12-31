// Independent verifier, built without the optimizer. Reconstruct the
// projected observations and exact rational gradient enclosures at both
// ends of every bracket and at the reported fitted point.
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
#include <algorithm>
using namespace std;
using I=int64_t;
constexpr I S=1048576,D=16777216;
void check(bool ok){if(!ok)throw runtime_error("invalid fit certificate");}
struct Row {
    I n,lo,mid,hi,gl,gu,g0,h0,cut;
    I actual=0,a=0,b=0,c=0,g=0,h=0,m=S;
    static I term(I q,I k,I y){
        return (q*k*D)/(q*k+(65536-q)*S)-D*y;
    }
    void add(I q,I y,I rate){
        I num=q*m,den=num+(65536-q)*S;
        I p=clamp((65536*num+den/2)/den,I(1),I(65535));
        m=clamp(m+rate*(65536*y-p)/256,S/2,2*S);
        actual++;g+=p-65536*y;h+=p*(65536-p);
        a+=term(p,lo,y);b+=term(p,mid,y);c+=term(p,hi,y);
    }
    void verify()const{
        check(n==actual && gl==b && gu==b+n && g0==g && h0==h);
        check(lo==S/2||a+n<=0);
        check(hi==2*S||c>=0);
        check(cut==(__int128(g)*g<=4*__int128(h)));
    }
};
int main(int argc,char**argv){
    check(argc==3);ifstream log(argv[2]);string line;
    vector<unsigned> masks;vector<I> corr;
    array<array<Row,256>,2> rows{};
    int count=0;I rate=0;
    while(getline(log,line)){
        istringstream in(line);string key;in>>key;
        if(key=="direction"){
            unsigned mask;I score;check(bool(in>>mask>>score));
            check(mask>0 && mask<32768);
            masks.push_back(mask);corr.push_back(score);
        }
        if(key=="bound"){
            I r,j;check(bool(in>>r>>j) && count<512 && j==count%256);
            if(count==256)rate=r;
            check(r==rate && r>=0 && r<256);
            auto &x=rows[count++/256][j];
            check(bool(in>>x.n>>x.lo>>x.mid>>x.hi>>x.gl>>x.gu>>x.g0>>x.h0>>x.cut));
            check(x.lo>=S/2 && x.lo<=x.mid && x.mid<=x.hi && x.hi<=2*S);
        }
    }
    check(masks.size()==8 && count==512 && rate>0);
    for(int j=1;j<256;j++){
        unsigned a=0;
        for(int k=0;k<8;k++)if(j>>k&1)a^=masks[k];
        check(a!=0);
    }
    ifstream data(argv[1],ios::binary);
    uint32_t x;I bits=0;
    while(data.read((char*)&x,4)){
        unsigned j=0;I p=x&65535,y=x>>31;check(p>0);
        for(int k=0;k<8;k++){
            int parity=__builtin_parity((x>>16)&masks[k]);
            corr[k]-=(65536*y-p)*(1-2*parity);
            j|=unsigned(parity)<<k;
        }
        rows[0][j].add(p,y,0);
        rows[1][j].add(p,y,rate);bits++;
    }
    check(data.eof() && !data.gcount() && bits>0);
    for(auto c:corr)check(c==0);
    for(auto &set:rows)for(auto &row:set)row.verify();
    cout<<"verified "<<bits<<" decisions, 8 Walsh correlations, 512 brackets\n";
}
