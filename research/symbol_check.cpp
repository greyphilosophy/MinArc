#include "codec.h"
#include "joint_src/image_patch.h"
#include "symbols.h"
int main(){
    assert(Warp::distance(0,0)==0);
    assert(Warp::distance(4,0)==2);
    assert(Warp::distance(4,6)==1);
    assert(Warp::stroke(4,1)==12 && Warp::stroke(12,3)==8);
    mt19937 engine(1);
    // Independent exhaustive reference for every possible transition.
    for(int h=1;h<=40;h++){
        vector<W> target(h),glyph(h+1);
        for(auto &r:target)r=engine();
        for(auto &r:glyph)r=engine();
        Warp warp;
        warp.consider(target,glyph,0);
        assert(warp.offers.size()==15);
        for(int op=0;op<5;op++)for(int dy=-1;dy<=1;dy++){
            auto row=[&](int i){
                return i<0||i>h?W(0):Warp::stroke(glyph[i],op);
            };
            int least=INT_MAX;
            for(int split=0;split<h;split++){
                int score=(dy?4:0)+(op?3:0);
                for(int i=0;i<h;i++)
                    score+=Warp::distance(target[i],row(i<split?i:i+dy));
                least=min(least,score);
            }
            auto actual=warp.offers[3*op+dy+1];
            assert(actual.cost==least && actual.row==row(h+dy));
        }
    }
    for(int w:{16,32,48,64,256,512,4096}){
        Symbols s(w,49);
        vector<B> row(w);
        for(int r=0;r<128;r++){
            for(auto &b:row)b=engine()%10<(r%7);
            s.scan(row.data(),r);
            for(int x=0;x<w;x++){
                int vals[8]{};
                s.features(x,engine(),vals);
                for(int v:vals)assert(abs(v)<=4096);
            }
        }
    }
}
