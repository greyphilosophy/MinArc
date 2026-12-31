#pragma once
#include "image_bits.h"
namespace image {
// Sort every possible byte by its palette entry. Duplicate colours keep
// distinct ranks, as do indices outside a short palette. The original
// table and its reserved bytes remain in the side stream.
inline void indexed(Bytes &file,Bytes &stream,bool dec,U off,U width,U height,U stride,bool nearest){
    U table=14+le(file,14);
    U order[256],rank[256],key[256];
    for(U i=0;i<256;i++){
        U p=table+4*i;
        key[i]=0;
        if(p+4<=off){
            U a=file[p],b=file[p+1],c=file[p+2];
            key[i]=256*max({a,b,c})+a+b+c;
        }
        U j=i;
        while(j && key[order[j-1]]>key[i]){
            order[j]=order[j-1];
            --j;
        }
        order[j]=i;
    }
    if(nearest){
        // Permute the IDs, never the stored palette. Start with the
        // brightness order so equal distances have a deterministic tie.
        require(table+1024<=off);
        auto distance=[&](U i,U j){
            int d=0;
            for(U c=0;c<3;c++){
                int delta=file[table+4*i+c]-file[table+4*j+c];
                d+=delta*delta;
            }
            return d;
        };
        for(U i=1;i<256;i++){
            U best=i;
            for(U j=i+1;j<256;j++)
                if(distance(order[j],order[i-1])<distance(order[best],order[i-1]))best=j;
            swap(order[i],order[best]);
        }
    }
    for(U i=0;i<256;i++)rank[order[i]]=i;
    Model model(dec,stream,false,8);
    for(auto &w:model.weights){fill_n(w,10,500);w[0]=1200;}
    for(U y=0;y<height;y++)for(U x=0;x<width;x++){
        U p=off+y*stride+x;
        U l=x?rank[file[p-1]]:0,t=y?rank[file[p-stride]]:l;
        U tl=x&&y?rank[file[p-1-stride]]:t,tr=y&&x+1<width?rank[file[p-stride+1]]:t;
        U ll=x>=2?rank[file[p-2]]:l,tt=y>=2?rank[file[p-2*stride]]:t;
        U pre=1,target=dec?0:rank[file[p]];
        for(int bit=7;bit>=0;bit--){
            U partial=pre-(1u<<(7-bit));
            U match=((l>>(bit+1))==partial)+2*((t>>(bit+1))==partial);
            U vote=((l>>bit)&1)+2*((t>>bit)&1)+4*((tl>>bit)&1)+8*((tr>>bit)&1);
            Model::Key keys={pre,l,t,tl,tr,l*256+t,ll*256+l,tt*256+t,
                             l*65536+t*256+tl,match*16+vote};
            for(U j=1;j<10;j++)keys[j]=hash32(keys[j]*256+pre);
            pre=2*pre+model.mix((target>>bit)&1,bit,keys,10,true,false,true);
        }
        if(dec)file[p]=B(order[pre-256]);
    }
    model.end(stream);
}

// Pixel runs and repeated colours are often more predictable than individual
// channel errors. All neighbours are complete, already decoded pixels.
inline void screen(Bytes &file,Bytes &stream,bool dec,U mode,U off,U width,
                   U height,U stride,U channels){
    if(channels==1){
        require(mode==screenMode || mode==paletteMode);
        return indexed(file,stream,dec,off,width,height,stride,mode==paletteMode);
    }
    require(mode!=paletteMode && (channels==3 || channels==4));
    bool reverse=mode==screenMode+1;
    // Start with small positive weights for sparse contexts. In reverse
    // order decay counts sooner and halve each weight update.
    Model model(dec,stream,false);
    for(auto &w:model.weights)for(auto &a:w)a=500;
    for(auto &w:model.weights)w[0]=1200;
    for(int j=16;j<80;j++)model.weights[j][1]=1800;
    auto pixel=[&](U i){
        U v=0;
        for(U c=0;c<channels;c++)v|=U(file[i+c])<<(8*c);
        return v;
    };
    U run=0,history=0;
    for(U y=0;y<height;y++){
        run=0;
        for(U x=0;x<width;x++){
            U i=off+y*stride+x*channels;
            U l=x?pixel(i-channels):0,t=y?pixel(i-stride):l;
            U tl=x&&y?pixel(i-stride-channels):t;
            U tr=y&&x+1<width?pixel(i-stride+channels):t;
            U ll=x>=2?pixel(i-2*channels):l;
            U tt=y>=2?pixel(i-2*stride):t;
            U shape=(l==t)+2*(t==tl)+4*(l==tl)+8*(t==tr)+16*(l==ll)+32*(t==tt);
            U sym=dec?0:pixel(i),v=0;
            U tag=0;
            for(U q:{l,t}){
                if(tag && t==l)break;
                Model::Key keys={0,shape,l,t,l*65537+t,shape*16+(history&15),
                    history&255,shape*32+U(magnitude(run)),l*8191+tl,t*8191+tr};
                for(auto &k:keys)k=hash32(k*2+tag);
                if(model.mix(sym==q,tag*8+(shape&7),keys,10,true,reverse)){v=q;break;}
                tag++;
            }
            if(tag==(l==t?1u:2u)){
                int first=0;
                for(U c=0;c<channels;c++){
                    U shift=8*(reverse && c<3?2-c:c);
                    int a=B(l>>shift),b=B(t>>shift),d=B(tl>>shift);
                    int pred=clamp(a+b-d,min(a,b),max(a,b));
                    U g=min(7,magnitude(abs(a-d)+abs(b-d)));
                    // The escape codes the original byte with conditional
                    // forecasts from the completed channels and neighbours.
                    U target=B(sym>>shift),pre=1;
                    for(int bit=7;bit>=0;bit--){
                        int center=(int(pre)<<(bit+1))-256+(1<<bit);
                        auto rel=[&](int candidate){
                            int delta=(candidate-center)*16/(1<<bit);
                            return U(clamp(delta,-32,32)+32);
                        };
                        U near=rel(a)*65+rel(b);
                        Model::Key keys={pre,v*257+pre,a*256+pre,b*256+pre,
                            pred*256+pre,shape*256+pre,near+4225*bit,
                            rel(pred+first)+65*(bit+8*g),v*65537+near,
                            rel(pred)+65*(bit+8*(shape&7))};
                        U ch0=reverse?16:0;
                        int a0=B(v>>ch0);
                        int err0=a0-B(l>>ch0),err1=a0-B(t>>ch0);
                        if(c==2){
                            int p0=B(v>>8);
                            int diff=p0-a0;
                            keys[7]=pre+256*p0;
                            keys[8]=pre+256*(B(diff)*32+p0/8);
                            keys[9]=rel(p0+diff)+65*(bit+8*(p0>>5));
                        }else if(c==1){
                            keys[8]=rel(a+err0)+65*rel(b+err1)+4225*bit;
                            keys[9]=rel(a0)+65*(bit+8*(a0>>5));
                        }else {
                            keys[1]=(a*256+b)*256+pre;
                            keys[8]=(d*256+pre);
                        }
                        for(auto &k:keys)k=hash32(k*4+c+131072);
                        pre=2*pre+model.mix((target>>bit)&1,16+c*16+2*bit+(g>4),keys,10,true,reverse);
                    }
                    v|=(pre-256)<<shift;
                    if(!c)first=int(pre)-256-pred;
                }
            }
            if(dec)for(U j=0;j<channels;j++)file[i+j]=B(v>>(8*j));
            run=v==l?run+1:0;
            history=(history<<2)+(v==l)+2*(v==t);
        }
    }
    model.end(stream);
}
}
