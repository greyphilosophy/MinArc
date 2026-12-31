#pragma once
#include "predict.h"
#include "../sfx/fields.h"
#define RASTER_DIRECTION 1
#define MINARC_MULTISCALE
#define DISCOVERY_ROW 4
#define DISCOVERY_SHIFT 4
#define RASTER_MODE 2
#define RASTER_RATE 13
#include "image_patch.h"
#define JOINT_PAGE
#define IMAGE_PATCH
#define PACK_FIELDS
namespace writePage {
#include "../sfx/raster.h"
}
#undef PACK_FIELDS
namespace readPage {
#include "../sfx/raster.h"
}
#undef IMAGE_PATCH
#undef JOINT_PAGE

struct Span { U begin,end,width; }; // width 0 ordinary, 1 numeric, >=8 bitmap
static vector<Span> detect(const Bytes &src){
    vector<Span> found;
    U n=src.size();
    auto mark=[&](U begin,U end,U w){
        if(!found.empty()&&found.back().width==w&&begin<=found.back().end+8192)
            found.back().end=end;
        else found.push_back({begin,end,w});
    };
    for(U i=0;i+1024<=n;i+=1024){
        U count=0;
        for(U j=i;j<i+1024;j+=4){
            U word;memcpy(&word,&src[j],4);
            count+=fields::rankOf(__builtin_bswap32(word))!=0;
        }
        if(count>=180)mark(i,i+1024,1);
    }
    for(U i=0;i+8192<=n;i+=8192){
        U best=~0u,width=0,total=0;
        U flat=0; for(U j=i;j<i+8192;j++)flat+=src[j]==0||src[j]==255;
        if(flat<4608)continue;
        // Uniform subsample of XOR population counts on candidate rows.
        for(U w=8;w<=1024;w++){
            U score=0;
            for(U j=i+1024;j<i+8192;j+=59)
                score+=__builtin_popcount(src[j]^src[j-w]);
            total+=score;
            if(score<best){best=score;width=w;}
        }
        if(best>0 && best<135 && best*2034<total)mark(i,i+8192,width);
    }
    sort(found.begin(),found.end(),[](Span a,Span b){return a.begin<b.begin;});
    vector<Span> plan;
    U start=0;
    for(auto a:found){
        if(a.begin<start || a.end-a.begin<(a.width==1?8192u:32768u))continue;
        if(a.width>1)a.end-=(a.end-a.begin)%a.width;
        if(start<a.begin)plan.push_back({start,a.begin,0});
        plan.push_back(a);start=a.end;
        if(plan.size()>=16)break;
    }
    if(start<n)plan.push_back({start,n,0});
    return plan;
}

template<bool undo> static void numeric(Bytes &b,U kind){
    require(b.size()%4==0);
    if(kind==1)fields::numeric<undo>(b.data(),b.size());
    else if(kind==2)fields::numeric<undo,16,64>(b.data(),b.size());
    else fields::numeric<undo,4,32>(b.data(),b.size());
}

// Capital letters and literal escape bytes have distinct two-byte codes.
// Variant 5 also folds CRLF and repeated spaces. No external word list.
static Bytes textMap(const Bytes &src,U kind,bool undo){
    Bytes out;
    for(size_t i=0;i<src.size();i++){
        B c=src[i];
        if(undo){
            if(c!=27){out.push_back(c);continue;}
            require(++i<src.size());c=src[i];
            if(c==27)out.push_back(c);
            else if(c>='a'&&c<='z')out.push_back(c-32);
            else if(c==1&&kind==5){out.push_back(13);out.push_back(10);}
            else if(c==2&&kind==5){out.push_back(32);out.push_back(32);}
            else require(false);
        }else{
            if(c==27)out.push_back(27);
            else if(c>='A'&&c<='Z'){out.push_back(27);c+=32;}
            else if(kind==5&&i+1<src.size()&&((c==13&&src[i+1]==10)||(c==32&&src[i+1]==32))){
                out.push_back(27);c=c==13?1:2;++i;
            }
            out.push_back(c);
        }
    }
    return out;
}

static Bytes transform(Bytes src,U route,bool undo){
    if(route==0)return src;
    if(route<=3){
        if(undo)numeric<true>(src,route);else numeric<false>(src,route);
    }else if(route<=5)return textMap(src,route,undo);
    else if(route==6)reverse(src.begin(),src.end());
    else require(false);
    return src;
}
