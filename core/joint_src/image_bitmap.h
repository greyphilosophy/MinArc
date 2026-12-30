#pragma once
#include "image_screen.h"
namespace image {
struct Bitmap {
    U offset,width,height,depth,stride,extent;
    Bitmap(const Bytes &h,U n){
        require(n<=limit && h.size()>=54 && h[0]=='B' && h[1]=='M');
        offset=le(h,10);width=le(h,18);
        U signedHeight=le(h,22);
        height=(signedHeight>>31)?0u-signedHeight:signedHeight;
        depth=le(h,26)>>16;
        require(le(h,14)>=40 && offset>=54 && le(h,14)<=offset-14 && offset<=h.size());
        require(width && width<=limit && height && height<=limit && (le(h,26)&65535)==1);
        require(le(h,30)==0 && (depth==1||depth==8||depth==24||depth==32));
        stride=((width*depth+31)/32)*4;
        require(offset<=n && stride<=(n-offset)/height);
        extent=offset+stride*height;
    }
};
// Screen expensive full-colour candidates by the fraction of exact
// horizontal or vertical copies. The screen runs only on the encoder.
#ifndef JX_READ
inline bool repeated(const Bytes &raw,const Bitmap &b){
    U copies=0,step=b.depth/8;
    for(U y=0;y<b.height;y++)for(U x=0;x<b.width;x++){
        auto p=raw.data()+b.offset+y*b.stride+x*step;
        copies+=(x && !memcmp(p,p-step,step)) || (y && !memcmp(p,p-b.stride,step));
    }
    return copies*5>=b.width*b.height;
}
#endif
// The stored row order is also the prediction order. Never rewrite a palette,
// unused alpha byte, row padding, profile or bytes following the pixel array.
inline void bitmap(Bytes &file,Bytes &side,Bytes &stream,U mode,bool dec){
    Bitmap b(dec?side:file,file.size());
    bool binary=mode==binaryMode;
    U channels=b.depth/8,step=binary?b.stride:b.width*channels;
    require(binary?(b.depth==1&&b.stride>=8):(channels && ((mode>=bmpMode && mode<binaryMode) || mode>=screenMode)));
    U body=step*b.height;
    if(!dec){
        side.assign(file.begin(),file.begin()+b.offset);
        for(U i=b.offset;i<b.extent;i+=b.stride)
            side.insert(side.end(),file.begin()+i+step,file.begin()+i+b.stride);
        side.insert(side.end(),file.begin()+b.extent,file.end());
    }else{
        require(side.size()==file.size()-body);
        copy_n(side.begin(),b.offset,file.begin());
        U j=b.offset;
        for(U i=b.offset;i<b.extent;i+=b.stride){
            copy_n(side.begin()+j,b.stride-step,file.begin()+i+step);
            j+=b.stride-step;
        }
        copy(side.begin()+j,side.end(),file.begin()+b.extent);
    }
    if(binary){
        if(dec){
            require(stream.size()>=4);Bytes empty;
            readPage::raster::run(file.data()+b.offset,body,b.stride,stream.data(),
                                  stream.data()+stream.size(),empty,true);
        }else{
            Bytes page(file.begin()+b.offset,file.begin()+b.extent);
            writePage::raster::run(page.data(),body,b.stride,nullptr,nullptr,stream,true);
        }
        return;
    }
    if(mode>=screenMode){
        screen(file,stream,dec,mode,b.offset,b.width,b.height,b.stride,channels);
        return;
    }
    U variant=mode-bmpMode;
    bool green=variant>=3;
    require(!green||channels>=3);
    Model model(dec,stream,true);
    Bytes rows(2*step);
    for(U y=0;y<b.height;y++)for(U x=0;x<b.width;x++){
        U j=(y%2)*step+x*channels,k=((y+1)%2)*step+x*channels;
        B *pixel=file.data()+b.offset+y*b.stride+x*channels;
        int first=0,prior=0;
        for(U c=0;c<channels;c++){
            int l=x?rows[j+c-channels]:y?rows[k+c]:0,t=y?rows[k+c]:l;
            int tl=x&&y?rows[k+c-channels]:t,tr=y&&x+1<b.width?rows[k+c+channels]:t;
            int prediction=clamp(l+t-tl,min(l,t),max(l,t));
            int value=0;
            if(!dec){
                value=pixel[c];
                if(green&&c<3)value=c?B(pixel[c==1?0:2]-pixel[1]+128):pixel[1];
            }
            int err=int(B(value-prediction+128))-128;
            int symbol=err<0?-2*err-1:2*err;
            U g=min(7,magnitude(abs(l-tl)+abs(t-tl)+abs(tr-t)));
            U shape=(l==t)+2*(t==tl)+4*(l==tl)+8*(t==tr);
            U dir=(l>tl)+2*(t>tl)+4*(tr>t)+8*(l>t);
            U base=128*c+g;
            Model::Key keys={c*8+g,c,base+8*shape,base+8*dir,
                base+8*U(prediction>>4),base+8*U(2*min(7,magnitude(first))+(first<0)),
                base+8*U((prior+128)>>4)};
            U pre=1;
            for(int d=7;d>=0;d--){
                auto ids=keys;
                for(auto &id:ids)id=id*256+pre;
                pre=2*pre+model.mix((symbol>>d)&1,(8*c+g)*8+d,ids,variant%3?7:1,variant%3==2);
            }
            int s=int(pre)-256;
            prior=(s&1)?-(s+1)/2:s/2;
            if(!c)first=prior;
            rows[j+c]=B(prediction+prior);
        }
        if(dec){
            copy_n(rows.data()+j,channels,pixel);
            if(green){
                pixel[1]=rows[j];pixel[0]=B(rows[j+1]+pixel[1]-128);
                pixel[2]=B(rows[j+2]+pixel[1]-128);
            }
        }
    }
    model.end(stream);
}
}
