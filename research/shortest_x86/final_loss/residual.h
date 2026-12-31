struct Residual {
 long long bias[256]={};
 unsigned idx,rate;
 int q;
 unsigned forecast(unsigned p,unsigned n){
  rate=n%16; idx=p>>(15-n/16);
  long long v=bias[idx] / (1LL<<rate);
  q=int(p)+int(v*p*(32767-p)/(1LL<<30));
  return q;
 }
 void update(unsigned y){
  auto &b=bias[idx]; b+=int(y*32768)-q;
  long long cap=32768LL<<rate;
  if(b>cap)b=cap;
  if(b< -cap)b=-cap;
 }
};
