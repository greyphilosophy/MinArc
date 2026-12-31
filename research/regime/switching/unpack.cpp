// Standalone research decoder. Only a mixture packet and output path are used.
#include "bank.h"
int main(int argc,char**argv) {
    if(argc!=3)return 1;
    ifstream in(argv[1],ios::binary);
    check(bool(in));
    U n=rd(in);
    check(n>0&&n<=10000000&&in.get()==3);
    int shift=in.get();check(shift>0&&shift<=30);
    Rules rules;
    for(Rule& rule:rules){
        rule.a=rd(in);rule.b=rd(in);rule.sign=in.get()-1;
        W lo=rd(in),hi=rd(in);
        W word=(hi<<32)|lo;
        memcpy(&rule.threshold,&word,8);
        rule.pause=rd(in);
        check(in&&rule.a>0&&rule.b>=0&&abs(rule.sign)<=1&&isfinite(rule.threshold));
    }
    AC coder;
    coder.b.v.assign(istreambuf_iterator<char>(in),{});
    coder.x=coder.b.get(32);
    Bank bank(rules);
    vector<B> raw(n);
    for(auto& c:raw)c=bank.byte<true>(coder,0,ldexp(1.,-shift));
    coder.check_end();
    ofstream output(argv[2],ios::binary);
    output.write((char*)raw.data(),raw.size());
    output.close();check(bool(output));
    stats();
}
