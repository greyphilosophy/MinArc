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
// Center signed differences in a byte. The anchor is the first
// channel, and the other two values are recovered modulo 256.
inline void color(B *p,U mode,bool inverse){
    int b=p[0],g=p[1],r=p[2];
    if(mode==redMode){
        if(!inverse){p[0]=r;p[1]=B(g-r+128);p[2]=B(b-g+128);}
        else{p[2]=b;p[1]=B(b+g-128);p[0]=B(p[1]+r-128);}
    }else if(mode==blueMode){
        if(!inverse){p[1]=B(g-b+128);p[2]=B(r-g+128);}
        else{p[1]=B(b+g-128);p[2]=B(p[1]+r-128);}
    }else{
        if(!inverse){p[0]=g;p[1]=B(b-g+128);p[2]=B(r-g+128);}
        else{p[0]=B(g+b-128);p[1]=b;p[2]=B(r+b-128);}
    }
}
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
    if(mode>=screenMode && mode<planeMode){
        screen(file,stream,dec,mode,b.offset,b.width,b.height,b.stride,channels);
        return;
    }
    bool plane=mode>=planeMode;
    require(!plane || b.depth==24);
    U variant=plane?5:mode-bmpMode;
    bool transform=variant>=3;
    require(!transform || channels>=3);
    // The encoder owns a scratch copy. Keep its transformed channels
    // in place until every plane is finished, including during decode.
    auto convert=[&](bool inverse){
        for(U row=b.offset;row<b.extent;row+=b.stride)
            for(U j=row;j<row+step;j+=channels)color(file.data()+j,mode,inverse);
    };
    if(!dec && transform)convert(false);
    Model model(dec,stream,true);
    vector<signed char> errors(plane?file.size():0);
    auto cls=[](int v){return U(2*min(7,magnitude(v))+(v<0));};
    for(U pass=0;pass<(plane?channels:1);pass++)
    for(U y=0;y<b.height;y++)for(U x=0;x<b.width;x++){
        U pos=b.offset+y*b.stride+x*channels;
        int first=0,prior=0;
        if(plane && pass){
            first=errors[pos];
            prior=errors[pos+pass-1];
        }
        for(U c=pass;c<(plane?pass+1:channels);c++){
            U i=pos+c;
            int l=x?file[i-channels]:y?file[i-b.stride]:0,t=y?file[i-b.stride]:l;
            int tl=x&&y?file[i-b.stride-channels]:t,tr=y&&x+1<b.width?file[i-b.stride+channels]:t;
            int prediction=clamp(l+t-tl,min(l,t),max(l,t));
            int err=int(B(file[i]-prediction+128))-128;
            int symbol=err<0?-2*err-1:2*err;
            U g=min(7,magnitude(abs(l-tl)+abs(t-tl)+abs(tr-t)));
            U shape=(l==t)+2*(t==tl)+4*(l==tl)+8*(t==tr);
            U dir=(l>tl)+2*(t>tl)+4*(tr>t)+8*(l>t);
            U base=128*c+g;
            Model::Key keys={c*8+g,c,base+8*shape,base+8*dir,
                base+8*U(prediction>>4),base+8*cls(first),base+8*U((prior+128)>>4)};
            if(plane){
                int left=x?errors[i-channels]:0,up=y?errors[i-b.stride]:0;
                keys[7]=base+8*cls(left);
                keys[8]=base+8*cls(up);
                // Right and below are legal only in a completed plane.
                int right=c && x+1<b.width?errors[i-1+channels]:0;
                int down=c && y+1<b.height?errors[i-1+b.stride]:0;
                int activity=mode==localMode?abs(left)+abs(up):abs(right)+abs(down)+abs(prior);
                keys[9]=base+8*U(magnitude(activity));
            }
            U pre=1;
            for(int d=7;d>=0;d--){
                auto ids=keys;
                for(auto &id:ids)id=id*256+pre;
                pre=2*pre+model.mix((symbol>>d)&1,(8*c+g)*8+d,ids,plane?10:variant%3?7:1,variant%3==2);
            }
            int s=int(pre)-256;
            prior=(s&1)?-(s+1)/2:s/2;
            if(!c)first=prior;
            if(plane)errors[i]=prior;
            file[i]=B(prediction+prior);
        }
    }
    if(dec && transform)convert(true);
    model.end(stream);
}
}
