#include <bits/stdc++.h>
namespace lens {
using namespace std;
using U=uint32_t;
constexpr int N=7;
struct Coder{
 U lo=0,hi=~0u;
 vector<unsigned char> buf;
 void push(U p,bool b){
   U mid=lo+((uint64_t(hi-lo)*p)>>16);
   if(b)lo=mid+1;else hi=mid;
   while((lo^hi)<(1u<<24)){buf.push_back(lo>>24);lo<<=8;hi=hi*256+255;}
 }
 void flush(){for(int i=24;i>=0;i-=8)buf.push_back(lo>>i);}
};
Coder streams[N];
int stage;
bool encode;
U wanted;
double weights[6]={.06,.06,.06,.06,.06,.70};

U counts,skipped,seen,limit;
U quant(double x){return clamp(int(65536/(1+exp(x))+.5),1,65535);}
U prob[N];
double loss[N];
FILE *trace;
void mix(){
 double sum=0;
 for(int i=0;i<6;i++)sum+=prob[i]*weights[i];
 prob[6]=clamp(int(sum+.5),1,65535);
}
template<class Model> void dump(Model& model){
 ofstream out("weights"+to_string(seen)+".bin",ios::binary);
 for(auto& m:model.Ya){
  out.write((char*)m.T.h,sizeof(m.T.h));
  out.write((char*)m.P.h,sizeof(m.P.h));
 }
 if(!out)exit(5);
}
void record(U c,bool forced){
 if(!limit)return;
 if(forced){++skipped;return;}
 ++counts;
 double total=0;
 for(int i=0;i<6;i++){weights[i]*=c?65536-prob[i]:prob[i]; total+=weights[i];}
 for(int i=0;i<6;i++)weights[i]=.9999*weights[i]/total+.0001/6;

 for(int i=0;i<N;i++){
   U p=prob[i];
   streams[i].push(p,c);
   loss[i]+=-log2((c?65536-p:p)/65536.);
 }
 fprintf(trace,"%u,%u,%u,%u,%u,%u,%u,%u\n",seen,prob[0],prob[1],prob[2],prob[3],prob[4],prob[5],c);
}
void finish(){
 for(int i=0;i<N;i++){
   auto& s=streams[i];
   fprintf(stderr,"%d,%u,%u,%u,%zu,%.6f\n",i,seen,counts,skipped,s.buf.size(),loss[i]);
   s.flush();ofstream f("stage"+to_string(i)+".bin",ios::binary);
   f.write((char*)s.buf.data(),s.buf.size());if(!f)exit(4);
 }
}
}
