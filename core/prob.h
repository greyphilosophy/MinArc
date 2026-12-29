#include "codec.h"
constexpr U D=1u<<30,BR=513,JB=514;
U K,BW;
vector<U> probs;
void init(W N){
 K=ceil(1.772*sqrt(double(N))); BW=32-__builtin_clz(K-1);
 probs.resize(JB+K);
 for(U i=0;i<=512;i++)probs[i]=i<<21;
 for(U i=0;i<K;i++){
 double x=sin((i+.5)*M_PI/(2*K));
 probs[JB+i]=clamp(U(round(D*x*x)),1u,D-1);
 }
}
