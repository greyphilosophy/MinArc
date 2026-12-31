// Independently replay the selected policy from serialized parameters and
// actual arithmetic bytes. File length is explicitly transmitted in 4 bytes.
#include "learner.h"
using namespace study;
static_assert(sizeof(double)==8 && numeric_limits<double>::is_iec559);
void check(bool ok){if(!ok)throw runtime_error("invalid packet");}
int main(int argc,char**argv){
    if(argc!=4)return 1;
    ifstream f(argv[1]);Rule r;
    check(bool(f>>r.a>>r.b>>r.sign>>r.threshold>>r.pause));
    check(r.a>0 && r.b>=0 && r.sign>=-1 && r.sign<=1 && isfinite(r.threshold));
    Bytes data=readfile(argv[2]);check(!data.empty()&&data.size()<=10000000);
    Gate encoder{r};AC ac;
    run<1>(data,encoder,&ac);ac.finish();
    ofstream out(argv[3],ios::binary);
    wr(out,data.size());out.put(2);wr(out,r.a);wr(out,r.b);out.put(r.sign+1);
    W bits;
    memcpy(&bits,&r.threshold,8);
    wr(out,U(bits));wr(out,U(bits>>32));wr(out,r.pause);
    out.write((char*)ac.b.v.data(),ac.b.v.size());out.close();check(bool(out));
    ifstream in(argv[3],ios::binary);U n=rd(in);
    check(n<=10000000 && in.get()==2);
    Rule p;
    p.a=rd(in);p.b=rd(in);p.sign=in.get()-1;
    W u=rd(in);u|=W(rd(in))<<32;
    memcpy(&p.threshold,&u,8);
    p.pause=rd(in);
    check(in && p.a>0 && p.b>=0 && p.sign>=-1 && p.sign<=1 && isfinite(p.threshold));
    Gate gate{p};
    AC decoder;decoder.b.v.assign(istreambuf_iterator<char>(in),{});
    decoder.x=decoder.b.get(32);
    Model model;Bytes recovered;
    for(U i=0;i<n;i++){
        U symbol=0;
        double loss=model.byte<2>(symbol,&decoder);
        recovered.push_back(B(symbol));
        if(gate.observe(loss))model.epoch++;
    }
    decoder.check_end();
    check(recovered==data && encoder.count==gate.count);
    cout<<n<<" "<<decoder.b.v.size()+26<<" "<<gate.count<<endl;
    stats();
}
