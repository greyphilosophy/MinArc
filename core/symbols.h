#pragma once
#include "warp.h"

// Incremental 8-connected components. Only finished components enter the
// dictionary. A match is a probability feature, never a replacement bitmap.
struct Symbols {
    struct Shape {
        int left=INT_MAX,right=-1,top=INT_MAX,bottom=-1;
        vector<pair<int,int>> points;
        bool fits() const { return right-left<48 && bottom-top<40; }
        void add(int x,int y){
            left=min(left,x);right=max(right,x);
            top=min(top,y);bottom=max(bottom,y);
            if(fits())points.emplace_back(x,y);
            else points.clear();
        }
        void absorb(Shape &s){
            if(s.fits())for(auto [x,y]:s.points)add(x,y);
            else {add(s.left,s.top);add(s.right,s.bottom);}
        }
        vector<W> bitmap() const {
            vector<W> v(bottom-top+1);
            for(auto [x,y]:points)v[y-top]|=W(1)<<(x-left+6);
            return v;
        }
    };
    struct Match { int cost; W row; int index,shift; };
    struct Prediction {
        int start;
        vector<Match> matches;
        Warp warp;
    };
    vector<int> above,owner;
    vector<Shape> active;
    vector<vector<W>> book;
    vector<Prediction> predictions;
    U learned=0,votes=0,remaining=0;
    U mode,warped=0;
    explicit Symbols(int width,U m=41):above(width,-1),owner(width,-1),mode(m){}
    void match(const Shape &s){
        if(!remaining||!s.fits()||s.bottom-s.top<2||s.points.size()<6)return;
        auto image=s.bitmap();
        int h=image.size();
        vector<Match> best;
        int limit=int(s.points.size())/2+4;
        for(auto &v:book){
            if(!remaining)break;
            --remaining;
            if(int(v.size())<h)continue;
            int delta=__builtin_ctzll(image[0])-__builtin_ctzll(v[0]);
            for(int shift=max(-5,delta-2);shift<=min(5,delta+2);shift++){
                auto align=[&](W r){return shift<0?r>>(-shift):r<<shift;};
                int cost=0;
                for(int r=h-1;r>=0 && cost<=limit;r--)
                    cost+=__builtin_popcountll(image[r]^align(v[r]));
                if(cost>limit)continue;
                best.push_back({cost,int(v.size())==h?0:align(v[h]),int(&v-book.data()),shift});
                limit=min(limit,cost+12);
            }
        }
        if(best.empty())return;
        sort(best.begin(),best.end(),[](Match a,Match b){
            return tie(a.cost,a.row,a.index,a.shift)<tie(b.cost,b.row,b.index,b.shift);
        });
        best.resize(min<size_t>(best.size(),32));
        int start=s.left-6,stop=min(int(owner.size()),s.right+4);
        for(int x=max(0,s.left-3);x<stop;x++){
            int prev=owner[x];
            if(prev<0||predictions[prev].matches[0].cost>best[0].cost)
                owner[x]=int(predictions.size());
        }
        Warp warp;
        if(mode>=48 && !(mode&4)){
            for(auto m:best)warp.consider(image,book[m.index],m.shift);
            warp.select();
        }
        predictions.push_back({start,move(best),move(warp)});
    }
    void scan(const B *row,int y){
        predictions.clear();
        fill(owner.begin(),owner.end(),-1);
        int w=above.size();
        // Bound dictionary work on pages with thousands of tiny components.
        remaining=64u*w;
        vector<int> next(w,-1),parent(active.size());
        iota(parent.begin(),parent.end(),0);
        auto root=[&](int id){
            while(parent[id]!=id){parent[id]=parent[parent[id]];id=parent[id];}
            return id;
        };
        for(int x=0;x<w;x++)if(row[x]){
            int id=x?next[x-1]:-1;
            for(int k=max(0,x-1);k<=min(w-1,x+1);k++)if(above[k]>=0){
                int other=root(above[k]);
                if(id<0)id=other;
                else if(id!=other){
                    active[id].absorb(active[other]);
                    parent[other]=id;
                }
            }
            if(id<0){
                id=active.size();parent.push_back(id);active.emplace_back();
            }
            active[id].add(x,y);
            next[x]=id;
        }
        vector<Shape> keep;
        vector<int> index(active.size(),-1);
        for(int id=0;id<int(active.size());id++)if(root(id)==id){
            auto &s=active[id];
            if(s.bottom==y){
                index[id]=keep.size();keep.push_back(move(s));
            }else if(s.fits()&&s.points.size()>=6&&s.bottom-s.top>=2){
                auto mask=s.bitmap();
                if(book.size()<2048)book.push_back(move(mask));
                else book[learned%2048]=move(mask);
                learned++;
            }
        }
        for(auto &id:next)if(id>=0)id=index[root(id)];
        above.swap(next);active.swap(keep);
        for(auto &s:active)match(s);
    }
    void features(int x,U left,int *out){
        int id=owner[x];
        if(id<0)return;
        votes++;
        auto &p=predictions[id];
        int bit=x-p.start;
        W prefix=0;
        int n=min({x,bit,8});
        for(int j=1;j<=n;j++)prefix|=W((left>>(j-1))&1)<<(bit-j);
        W mask=((W(1)<<n)-1)<<(bit-n);
        if(mode>=48 && !(mode&4)){
            p.warp.vote(bit,mask,prefix,out+4);
            warped++;
        }
        int base=p.matches[0].cost,dist[2]={32,32};
        U freq[2]={1,1};
        for(auto m:p.matches){
            U v=(m.row>>bit)&1;
            int d=m.cost-base+4*__builtin_popcountll((prefix^m.row)&mask);
            dist[v]=min(dist[v],d);
            freq[v]+=(1u<<18)>>min(d/2,19);
        }
        int vote=image::Dictionary::lg(freq[1])-image::Dictionary::lg(freq[0]);
        out[0]=8*vote;
        out[1]=32*(dist[0]-dist[1]);
        out[2]=vote*32/(4+base);
        out[3]=base<4?out[1]:0;
    }
};
