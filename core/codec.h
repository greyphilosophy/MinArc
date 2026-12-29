#pragma once
#include <bits/stdc++.h>
#include <zlib.h>
#include <sys/resource.h>
#include <omp.h>
using namespace std;
using U=uint32_t;using B=unsigned char;using W=uint64_t;
const U block=1<<26, pad=132, H=4096;
struct Bits {
 vector<B> v;W pos=0;
 void put(U x,int n=1){while(n--){if(!(pos%8))v.push_back(0);v.back()|=((x>>n)&1)<<(7-pos%8);pos++;}}
 U get(int n=1){U x=0;while(n--){if(pos>=v.size()*8)throw runtime_error("short");x=x*2+((v[pos/8]>>(7-pos%8))&1);pos++;}return x;}
};
struct AC {
 U lo=0,hi=~0u,x=0; W pending=0;Bits b;
 void emit(U bit){b.put(bit);while(pending){b.put(bit^1);pending--;}}
 template<bool dec> U code(U p,U bit=0){
 if(!p||p==(1u<<30)){if(!dec&&bit!=(p==(1u<<30)))abort();return p==(1u<<30);}
 U mid=lo+(((W(hi)-lo+1)*((1u<<30)-p))>>30);
 if(dec)bit=x>=mid;
 if(bit)lo=mid;else hi=mid-1;
 for(;;){
 if(!((lo^hi)>>31)){if(!dec)emit(lo>>31);}
 else if((lo&0x40000000)&&!(hi&0x40000000)){
 lo^=0x40000000;hi^=0x40000000;x^=0x40000000;if(!dec)pending++;
 }else break;
 lo*=2;hi=hi*2+1;if(dec)x=x*2+b.get();
 }return bit;
 }
 void check_end(){
 // The decoder consumes 32 initial bits and one per renormalization.
 // Termination adds two bits and zero fill to a byte boundary.
 W rest=b.v.size()*8-b.pos;
 if(rest<2||rest>9||b.get(int(rest)))throw runtime_error("bad arithmetic padding");
 }
 void finish(){pending++;emit(lo>>30);b.put(0,32);}
};
void stats(){
 rusage r;getrusage(RUSAGE_SELF,&r);cerr<<"cpu_s "<<double(clock())/CLOCKS_PER_SEC<<" rss_KiB "<<r.ru_maxrss<<endl;
}
void wr(ostream &f,U v){for(int i=0;i<4;i++)f.put(v>>(8*i));}
U rd(istream &f){U v=0;for(int i=0;i<4;i++)v|=U(B(f.get()))<<(8*i);return v;}
