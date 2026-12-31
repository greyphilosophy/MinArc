#include "common.h"
struct Cursor{
 Bits src;
 vector<double> tree;
 vector<W> bits;
 size_t node=0,leaf=0;
 void loadFiles(string path,bool baseline){
  src.v=load<B>(path);tree=load<double>(path+".charge");
  if(baseline){for(auto &r:load<Rec>("measure"))bits.push_back(r.loss);}
  else bits=load<W>(path+".bits");
 }
 double temporal(){
  if(!src.get()){readp(src,src.get(2));return bits.at(leaf++)/1048576.;}
  double l=temporal();return l+temporal();
 }
 double skip(int tag){
  if(tag==3){node++;double a=skip(src.get(2));node++;return a+skip(src.get(2));}
  int p=readp(src,tag);
  if(p==255&&src.get()){double l=temporal();return l+temporal();}
  return bits.at(leaf++)/1048576.;
 }
 void check(){assert(leaf==bits.size()&&node==tree.size()&&(src.pos+7)/8==src.v.size());}
};
Cursor a,b;Bits result;
double projected=0,oldbits=0,newbits=0;W changes=0,accepted=0,prunes=0;
void splice(){
 W x=a.src.pos,y=b.src.pos;
 double left=a.tree.at(a.node++),right=b.tree.at(b.node++);
 int t=a.src.get(2),u=b.src.get(2);
 if(t==3&&u==3){result.put(3,2);splice();splice();return;}
 assert(u!=3);
 double m=a.skip(t),n=b.skip(u);oldbits+=m;newbits+=n;
 bool same=(a.src.pos-x==b.src.pos-y);
 for(W i=0;same&&i<a.src.pos-x;i++)same=((a.src.v[(x+i)/8]>>(7-(x+i)%8))&1)==((b.src.v[(y+i)/8]>>(7-(y+i)%8))&1);
 if(!same)changes++;
 if(!same&&right+n<left+m){
  accepted++;prunes+=t==3;projected+=left+m-right-n;
  copybits(result,b.src,y,b.src.pos);
 }else copybits(result,a.src,x,a.src.pos);
}
int main(int argc,char**argv){
 assert(argc==3);
 a.loadFiles("original",true);b.loadFiles(argv[1],false);splice();a.check();b.check();save(argv[2],result.v);
 cerr<<setprecision(14)<<"changes "<<changes<<" accepted "<<accepted<<" branch_cuts "<<prunes<<" local_saving_estimate "<<projected/8<<" old_loss "<<oldbits/8<<" proposed_loss "<<newbits/8<<endl;stats();
}
