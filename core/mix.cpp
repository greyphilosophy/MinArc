#include "codec.h"
#include "price.h"
#include "tree.h"
struct Fit{
 vector<Span> entries=vector<Span>(2*D16);
 vector<double> costs=vector<double>(D16);
 Bits tree;
 void load(string name){
 ifstream f(name,ios::binary|ios::ate);if(!f)abort();tree.v.resize(f.tellg());f.seekg(0);
 f.read((char*)tree.v.data(),tree.v.size());if(!f)abort();
 if(!ifstream(name+".loss",ios::binary).read((char*)costs.data(),D16*sizeof(double)))abort();
 if(!ifstream(name+".spans",ios::binary).read((char*)entries.data(),2*D16*sizeof(Span)))abort();
 }
};
Fit fits[2];Bits result;U taken[2]={};double advantage=0;
void mergeAt(U a,U bound){
 U key=bound+a;
 if(bound<D16&&fits[0].entries[2*bound+a].end&&fits[1].entries[2*bound+a].end){
 result.put(3,2);mergeAt(a,bound*2);mergeAt(a+bound,bound*2);return;}
 double score[2]={};
 for(int k=0;k<2;k++){
 score[k]=fits[k].entries[key].loss;
 for(U j=a;j<D16;j+=bound)score[k]+=fits[k].costs[j];}
 int k=score[1]<score[0];taken[k]++;advantage+=score[0]-score[k];
 auto &src=fits[k];auto sp=src.entries[key];if(sp.end<=sp.begin)abort();
 src.tree.pos=sp.begin;while(src.tree.pos<sp.end)result.put(src.tree.get());
}
int main(int argc,char**argv){
 if(argc!=4)return 2;
 fits[0].load(argv[1]);fits[1].load(argv[2]);mergeAt(0,1);
 ofstream f(argv[3],ios::binary);f.write((char*)result.v.data(),result.v.size());f.close();if(!f)abort();
 cerr<<"regular "<<taken[0]<<" feedback "<<taken[1]<<" predicted_delta_bytes "<<advantage/8<<" ";stats();}
