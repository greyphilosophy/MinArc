from pathlib import Path
import sys,hashlib
s=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(s).hexdigest()=='20b557d8a1eef86a91e8e65514e0e31d378f12b4910299f9de429cc1311588d9'
s=s.decode()
def patch(a,b):
    global s
    if s.count(a)!=1: raise ValueError(a)
    s=s.replace(a,b)
patch('a k=log(65536./Zc-1)', 'lens::prob[0]=Zc;a k=log(65536./Zc-1)')
patch('a XC=k<0?', 'lens::prob[1]=lens::quant(e);a XC=k<0?')
patch('e+=m*(.82f*.2f);','e+=m*(.82f*.2f);lens::prob[2]=lens::quant(e);')
patch('e+=y;a Q=G(e+Z);','e+=y;lens::prob[3]=lens::quant(e);a Q=G(e+Z);')
patch('e+=.4f*Z;', 'e+=.4f*Z;lens::prob[4]=lens::quant(e);')
patch(',c=Yh?Yh>>g&1:t.E(Zc);Xp=', ';lens::prob[5]=Zc;if(lens::limit)lens::mix();c=Yh?Yh>>g&1:lens::encode?(lens::wanted>>g)&1:splice9::read(t,D,lens::limit?lens::prob[lens::stage]:Zc);lens::record(c,Yh);Xp=')
patch('int main(int q,char**s){','''int main(int q,char**s){
if(q==5){
 splice9::active=true;splice9::init();splice9::extra=atoi(s[4]);
 if(splice9::extra<0||splice9::extra>4)return 1;
 q=4;
}
if(q==4){
 lens::encode=string(s[2])=="encode";lens::stage=atoi(s[2]);lens::limit=atoi(s[3]);
 if(lens::stage<0||lens::stage>=lens::N||!lens::limit||lens::limit>767389)return 2;
 lens::trace=fopen("bits.csv","w");if(!lens::trace)return 3;
 q=2;
}''')
patch(')t.L();for(auto&t:r)',')if(!lens::encode)t.L();if(lens::limit)lens::dump(p);for(auto&t:r)')
patch('o[k]=p.K();','if(lens::encode){int ch=getc(::t.c);if(ch<0)return 6;lens::wanted=p.XQ(ch);}o[k]=p.K();if(lens::encode&&p.XQ(o[k])!=lens::wanted)return 7;')
patch('if(!p.n)p.Xb.J(p.D=p.XQ(o[k]));','''if(!p.n)p.Xb.J(p.D=p.XQ(o[k]));
if(lens::limit){
 putchar(o[k]);++lens::seen;
 if(splice9::active&&lens::seen==8192)splice9::restore(::t);
 if(lens::seen==lens::limit){lens::dump(p);lens::finish();return ferror(stdout);}
}''')
print('#include "lens.h"')
print('#include "switch.h"')
print(s)
