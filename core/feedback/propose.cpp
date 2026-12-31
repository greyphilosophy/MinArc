#include "common.h"
// Fit an effective binomial objective to each observed adaptive cost curve.
// With a frozen log-odds correction the score is sum(q-y), curvature sum(q*(1-q)).
struct Row{
 double mass=0,ones=0,charge=0;
 W leaves=0,changed=0,pruned=0;
 Row operator+(Row b)const{return {mass+b.mass,ones+b.ones,charge+b.charge,leaves+b.leaves,changed+b.changed,pruned+b.pruned};}
};
Bits src,dst;vector<Rec> records;size_t at=0;double blend,penalty,loss[513],measured=0;W countBits=0;
Row observation(int p){
 auto &r=records.at(at++);W n=r.n[0]+r.n[1];countBits+=n;
 double mass=n,ones=r.n[1];measured+=r.loss/1048576.;
 if(p&&p!=512){
  double x=p/512.,eff=(r.var/4294967296.)/(x*(1-x));
  eff=clamp(eff,0.,2.*n);
  double y=clamp(eff*x-r.grad/65536.,0.,eff);
  mass+=blend*(eff-n);ones+=blend*(y-ones);
 }else {mass*=1-blend*.35;ones*=1-blend*.35;}
 return {mass,ones,0,1};
}
double cost(const Row&r,int p){
 if(!p)return r.ones>0?1e90:0;
 if(p==512)return r.mass-r.ones>0?1e90:0;
 return r.ones*loss[p]+(r.mass-r.ones)*loss[512-p];
}
Row timeNode(){
 if(src.get()){auto a=timeNode();auto b=timeNode();return a+b;}
 int p=readp(src,src.get(2));auto a=observation(p);a.charge=cost(a,p);return a;
}
Row visit(int depth){
 W begin=src.pos,mark=dst.pos;int tag=src.get(2),orig=-1;Row r;
 if(tag==3){
  dst.put(3,2);auto left=visit(depth+1);auto right=visit(depth+1);
  r=left+right;r.charge+=2*penalty;
 }else{
  int p=readp(src,tag);
  if(p==255&&src.get()){auto a=timeNode();auto b=timeNode();r=a+b;}
  else {orig=p;r=observation(p);r.charge=cost(r,p);}
  copybits(dst,src,begin,src.pos);r.charge+=(src.pos-begin)*penalty;
 }
 if(depth<12)return r;
 int best=-1;
 auto trial=[&](int p,int len){
  double c=cost(r,p)+penalty*len;
  if(c+1e-7<r.charge){r.charge=c;best=p;}
 };
 if(r.mass==0)trial(256,2);
 else if(!r.ones||r.ones==r.mass)trial(r.ones?512:0,3);
 else {
  trial(256,2);
  for(int k=2;k<=9;k++){
   int v=int(r.ones/r.mass*(1<<k));if(!(v&1))--v;
   for(int u:{v,v+2})if(u>0&&u<(1<<k)){int p=u<<(9-k);trial(p,4+k+(p==255));}
  }
 }
 if(best>=0){
  assert(best!=orig);rewindTo(dst,mark);emit(dst,best);
  r.changed=orig>=0;r.pruned=r.leaves-1;
 }
 return r;
}
int main(int argc,char**argv){
 assert(argc==6);src.v=load<B>(argv[1]);records=load<Rec>(argv[2]);
 blend=stod(argv[3]);penalty=stod(argv[4]);assert(blend>=0&&blend<1&&penalty>0);
 for(int i=1;i<=512;i++)loss[i]=-log2(i/512.);
 auto result=visit(0);assert((src.pos+7)/8==src.v.size()&&at==records.size());
 save(argv[5],dst.v);
 cerr<<setprecision(14)<<"observations "<<countBits<<" loss_bytes "<<measured/8<<" leaves "<<at<<" removed "<<result.pruned<<" changed "<<result.changed<<" raw_tree "<<dst.v.size()<<endl;stats();
}
