#include "bank.h"
int main(int argc,char**argv){
    if(argc!=4)return 1;
    auto data=readfile(argv[1]);
    check(!data.empty()&&data.size()<=10000000);
    int shift=stoi(argv[2]);check(shift>=1&&shift<=30);
    ofstream out(argv[3],ios::binary);
    wr(out,data.size());out.put(3);out.put(shift);
    Rules rules;
    int i=0;
    for(string name:{"policy","refined","signedrule"}){
        auto &r=rules[i++];ifstream f("policies/"+name);
        check(bool(f>>r.a>>r.b>>r.sign>>r.threshold>>r.pause));
        check(r.a>0&&r.b>=0&&r.sign>=-1&&r.sign<=1&&isfinite(r.threshold));
        wr(out,r.a);wr(out,r.b);out.put(r.sign+1);
        W u;memcpy(&u,&r.threshold,8);
        wr(out,U(u));wr(out,U(u>>32));wr(out,r.pause);
    }
    Bank enc(rules);AC ac;
    for(U c:data)enc.byte<false>(ac,c,ldexp(1.,-shift));
    ac.finish();out.write((char*)ac.b.v.data(),ac.b.v.size());out.close();check(bool(out));
    ifstream in(argv[3],ios::binary);
    U n=rd(in);check(n<=10000000&&in.get()==3);
    int scale=in.get();check(scale>0&&scale<=30);
    Rules parsed;
    for(auto &r:parsed){
        r.a=rd(in);r.b=rd(in);r.sign=in.get()-1;
        W u=rd(in);u|=W(rd(in))<<32;memcpy(&r.threshold,&u,8);
        r.pause=rd(in);check(in&&r.a>0&&r.b>=0&&r.sign>=-1&&r.sign<=1&&isfinite(r.threshold));
    }
    Bank dec(parsed);AC reader;reader.b.v.assign(istreambuf_iterator<char>(in),{});
    reader.x=reader.b.get(32);
    Bytes decoded;
    for(U j=0;j<n;++j)decoded.push_back(dec.byte<true>(reader,0,ldexp(1.,-scale)));
    reader.check_end();check(decoded==data);
    cout<<argv[1]<<" "<<shift<<" "<<69+reader.b.v.size();
    for(auto &g:dec.gates)cout<<" "<<g.count;
    cout<<endl;
    stats();
}
