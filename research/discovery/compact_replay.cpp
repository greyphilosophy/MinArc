#define main unused_outcome_main
#include "../../core/outcome/main.cpp"
#undef main
#include "compact.h"

template<int M>
static void verify(const vector<B>& raw, int grid){
    U width=widths[grid];
    string id=to_string(M)+(M==4?string():to_string(grid));
    ifstream stream("s"+id,ios::binary), trace("forecasts",ios::binary), costs("c"+id,ios::binary);
    AC ac;
    ac.b.v.assign(istreambuf_iterator<char>(stream),{});
    Reader r;
    compact::Bank<M,1> bank{};
    W tags=0, data=0, pos=0;
    int last=4;
    auto close=[&](){
        U bits=ac.b.pos-pos+2;
        data+=bits;
        if constexpr(M!=4){
            for(int j=0;j<4;j++){
                U price=rd(costs);
                if(!costs || (j==last && price!=bits))throw runtime_error("row mismatch");
            }
        }
    };
    for(U i=0;i<raw.size();++i){
        if(i%width==0){
            if(i)close();
            r.start(ac);
            tags+=tag(last,r.choice);last=r.choice;
            pos=ac.b.pos;
        }
        U value=0;
        for(U k=0;k<8;k++){
            Forecasts f;
            if(!trace.read((char*)f.data(),16))throw runtime_error("short record");
            int h=trace.get();
            if(h<0)throw runtime_error("short history");
            bank.begin(f[M==4?r.choice:0],k,h);
            U bit=ac.code<true>(bank.apply(f[r.choice]));
            bank.learn(bit);
            value=2*value+bit;
        }
        if(value!=raw[i])throw runtime_error("byte mismatch");
    }
    close();
    r.finish(ac);
    if((data+tags+39)/8!=ac.b.v.size())throw runtime_error("framing mismatch");
    cout<<id<<" "<<data+tags<<" "<<tags<<endl;
}
int main(int argc,char**argv){
    if(argc!=2)return 2;
    for(U low=0;low<32;++low)for(U upper:{0u,~31u,0xabcd1230u & ~31u}){
        U h=low|upper,ref=compact::direct(h);
        if(compact::getKey<1>(h)!=ref || compact::getKey<2>(h)!=ref ||
           compact::getKey<3>(h)!=ref || compact::getKey<4>(h)!=ref)return 3;
    }
    ifstream source("raw",ios::binary);
    vector<B> raw(istreambuf_iterator<char>(source),{});
    for(int j=0;j<5;j++){
        verify<0>(raw,j); verify<1>(raw,j); verify<2>(raw,j); verify<3>(raw,j);
    }
    verify<4>(raw,stoi(argv[1]));
}
