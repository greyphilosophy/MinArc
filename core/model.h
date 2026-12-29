#include "prob.h"
constexpr U TEMP=1u<<31,LINK=1u<<30,L=20;
struct Model{
 Bits b;vector<U> t,a;int m;
 U prob(U tag){
 if(!tag)return 256;
 if(tag==1)return b.get()*512;
 if(tag!=2)throw runtime_error("invalid leaf tag");
 if(m)return JB+b.get(BW);
 U k=2+b.get(3);return (2*b.get(k-1)+1)<<(9-k);
 }
 U timeTree(bool split,int level=1){
 if(level>11||(level==11&&split))throw runtime_error("time tree too deep");
 if(!split)return prob(b.get(2));
 if(a.size()>=LINK)throw runtime_error("oversized time tree");
 U id=a.size();a.resize(id+2);
 a[id]=timeTree(b.get(),level+1);a[id+1]=timeTree(b.get(),level+1);return TEMP+id;
 }
 void read(U off,U path,int d,int width,int depth=0){
 U tag=b.get(2);
 if(tag==3){
 if(depth>=1024)throw runtime_error("history too deep");
 if(d==width){
 U id=t.size();if(id>=LINK)throw runtime_error("oversized history tree");t.resize(id+16);t[off+path]=LINK+id;
 off=id;path=0;d=0;width=4;}
 read(off,path,d+1,width,depth+1);read(off,path+(1<<d),d+1,width,depth+1);return;}
 U p=prob(tag);
 if((!m&&p==255)||(m&&p==JB+K)){if(b.get())p=timeTree(true);else if(m)abort();}
 for(U j=path;j<(1u<<width);j+=1u<<d)t[off+j]=p;
 }
 void parse(){t.resize(1<<L);read(0,0,0,L);if((b.pos+7)/8!=b.v.size()||b.get((8-b.pos%8)%8))throw runtime_error("bad model padding");}
 inline U forecast(W h,U i,const B*src,U bin)const{
 U p=t[h&((1<<L)-1)];W bits=h>>L;int d=L;
 while(p&LINK){
 if(d>=64){U j=pad*8+i-d-4;bits=(U(src[j/8])*256+src[j/8+1])>>(12-j%8);}
 p=t[(p^LINK)+(bits&15)];bits>>=4;d+=4;
 }
 while(p&TEMP){p=a[(p^TEMP)+((bin>>9)&1)];bin<<=1;}
 return probs[p];
 }
};
