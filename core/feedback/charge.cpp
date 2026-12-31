#include "codec.h"
#include "price.h"
#include "charge.h"
void save(string file,const vector<B>&v){
 ofstream f(file,ios::binary);f.write((char*)v.data(),v.size());f.close();if(!f)abort();
}
int main(int argc,char**argv){
 if(argc!=2)return 2;string name=argv[1];prices();
 ifstream f(name,ios::binary|ios::ate);if(!f)abort();
 Coder c(5,false);
 c.model.v.resize(f.tellg());f.seekg(0);f.read((char*)c.model.v.data(),c.model.v.size());if(!f)abort();
 c.node(0,0,0,180,180,0);if((c.model.pos+7)/8!=c.model.v.size())abort();
 c.ac.finish();c.plain.finish();
 save(name+".asp",c.ac.b.v);save(name+".ms",c.plain.b.v);
 ofstream o(name+".charge",ios::binary);
 o.write((char*)c.charges.data(),c.charges.size()*sizeof(double));o.close();if(!o)abort();stats();
}
