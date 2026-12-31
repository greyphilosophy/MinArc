#include "codec.h"
#include "joint_src/image_patch.h"
#include "symbols.h"
int main(){
    mt19937 engine(1);
    for(int w:{16,32,48,64,256,512,4096}){
        Symbols s(w);
        vector<B> row(w);
        for(int r=0;r<128;r++){
            for(auto &b:row)b=engine()%10<(r%7);
            s.scan(row.data(),r);
            for(int x=0;x<w;x++){
                int vals[4]{};
                s.features(x,engine(),vals);
                for(int v:vals)assert(abs(v)<=4096);
            }
        }
    }
}
