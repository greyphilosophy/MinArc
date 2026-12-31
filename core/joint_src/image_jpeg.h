#pragma once
#include "image_bits.h"
namespace image {
// Preserve the original Huffman decisions. A decoded coefficient is a
// prediction context, never a replacement for the source JPEG bit string.
struct Scan {
    struct Huffman {
        U start[17]{},count[17]{},base[17]{};
        B symbol[256]{};
    } ht[8];
    struct Block {
        int q[64]{};
        U nz=0;
    };
    struct Component {
        U id=0,h=0,v=0,dc=0,ac=0,previous=0;
        int64_t dcValue=0;
        vector<Block> north;
        Block west[4]{};
    } comp[3];
    // Only one block for each chroma component per MCU. The second
    // component has completed its block before the third reads it.
    bool paired() const {
        return channels==3 && comp[1].h==1 && comp[1].v==1 &&
               comp[2].h==1 && comp[2].v==1;
    }
    U activityY=0;
    Block cb{};
    U width=0,height=0,channels=0,maxH=1,maxV=1,interval=0;
    U offset=0,used=0,buf=0,mode;
    Bytes &file;
    bool reading;
    Model model;
    Scan(Bytes &raw,Bytes &stream,U variant,bool dec):
        mode(variant),file(raw),reading(dec),model(dec,stream,false){}

    void frame(const Bytes &h,U j,U e){
        auto be=[&](U i){return U(h[i])*256+h[i+1];};
        require(!channels && j+6<=e && h[j]==8);
        height=be(j+1);width=be(j+3);channels=h[j+5];j+=6;
        require(height&&width&&(channels==1||channels==3)&&e==j+3*channels);
        for(U c=0;c<channels;c++,j+=3){
            auto &a=comp[c];a.id=h[j];a.h=h[j+1]/16;a.v=h[j+1]%16;
            require(a.h&&a.v&&a.h<=4&&a.v<=4);
            if(channels==1)require(a.h==1&&a.v==1);
            for(U t=0;t<c;t++)require(comp[t].id!=a.id);
            maxH=max(maxH,a.h);maxV=max(maxV,a.v);
        }
    }
    void tablesFrom(const Bytes &h,U j,U e){
        while(j<e){
            U t=h[j++];require(!(t&0xec)&&j+16<=e);
            auto &a=ht[t%16+4*(t/16)];
            U start=0,base=0;
            for(int d=1;d<=16;d++){
                a.start[d]=start;a.base[d]=base;a.count[d]=h[j++];
                require(start+a.count[d]<(1u<<d));
                start=2*(start+a.count[d]);base+=a.count[d];
            }
            require(base && base<=256 && j+base<=e);
            copy_n(h.begin()+j,base,a.symbol);j+=base;
        }
    }

    // One baseline scan in frame-component order. Unknown coding modes
    // decline the offer. APP and COM data stay opaque, even invalid ICC.
    U header(const Bytes &h){
        auto be=[&](U i){require(i+1<h.size());return U(h[i])*256+h[i+1];};
        require(be(0)==0xffd8);
        for(U i=2;i+4<=h.size();){
            require(h[i]==255);
            U m=h[i+1],j=i+4,e=i+2+be(i+2);
            require(j<=e && e<=h.size());
            if(m==0xc0){
                frame(h,j,e);
            }else if(m==0xc4){
                tablesFrom(h,j,e);
            }else if(m==0xdd){
                require(e==j+2);interval=be(j);
            }else if(m==0xda){
                require(channels && e==j+4+2*channels && h[j++]==channels);
                for(U k=0;k<channels;k++){
                    auto &a=comp[k];require(h[j++]==a.id);
                    U s=h[j++];require(!(s&0xcc));a.dc=s>>4;a.ac=4+(s&15);
                }
                require(h[j]==0&&h[j+1]==63&&h[j+2]==0);return e;
            }else require(m==0xdb || m==0xfe || (m>=0xe0 && m<=0xef));
            i=e;
        }
        throw runtime_error("missing JPEG scan");
    }
    void literal(U b){
        require(offset<file.size());
        if(reading)file[offset]=B(b);else require(file[offset]==b);
        ++offset;
    }
    U next(){
        require(offset<file.size());
        return reading?0:((file[offset]>>(7-used))&1);
    }
    U accept(U bit){
        buf=buf*2+bit;
        if(++used==8){
            literal(buf);if(buf==255)literal(0);
            buf=used=0;
        }
        return bit;
    }
    U direct(){return accept(model.bit(next()));}
    void align(){while(used)direct();}

    // Keep the seven scan contexts as controls. The third variant adds
    // block occupancy and same-frequency signs/magnitudes in two directions.
    U symbol(U c,U k,U prev,U nz,const Block &left,const Block &up){
        auto &a=comp[c];auto &tree=ht[k?a.ac:a.dc];
        U coarse=2*(c!=0)+(k==0),band=magnitude(k),g=8*coarse+band;
        U activity=magnitude(a.previous);
        Model::Key keys={coarse,coarse*64+k,g,coarse*256+prev,
            g*8+activity,g*8+U(magnitude(nz)),(coarse*64+k)*8+activity,
            g*16+U(magnitude(left.nz+up.nz)),(c*64+k)*16+U(magnitude(left.q[k])),
            (c*64+k)*16+U(magnitude(up.q[k]))};
        if(c && (mode==activityMode || mode==axialMode)){
            U info=c==1?magnitude(activityY):magnitude(cb.nz);
            keys[8]=g*16+info;
            keys[9]=c==1?(g*8+activity)*16+info:(g*8+info)*16+U(magnitude(cb.q[k]));
        }
        U path=0;
        for(U d=1;d<=16;d++){
            auto ids=keys;
            for(auto &id:ids)id=((id*0x9e3779b9u+(1u<<(d-1))+path)*0x85ebca6bu)>>16;
            U bank=g*4+min(3u,d-1);
            path=2*path+accept(model.mix(next(),bank,ids,mode>=coefficientMode?10:7,mode!=jpegMode));
            U r=path-tree.start[d];
            if(r<tree.count[d])return tree.symbol[tree.base[d]+r];
        }
        throw runtime_error("invalid JPEG prefix");
    }
    int amplitude(U c,U k,U size,int l,int t){
        if(!size)return 0;
        U value=0;
        for(U j=0;j<size;j++){
            if(mode<coefficientMode){value=value*2+direct();continue;}
            U prefix=(1u<<j)+value;
            U base=((c*64+k)*16+size),signs=(l>0)+2*(t>0)+4*(l!=0)+8*(t!=0);
            U band=magnitude(k),mag=magnitude(abs(l)+abs(t));
            Model::Key keys={size,base,signs,size*16+signs,band*32+mag,
                             base*16+signs,base*32+mag};
            bool cross=mode>=chromaMode && c==2 && k;
            if(cross){
                int ref=cb.q[k];
                U state=2*magnitude(ref)+(ref<0);
                keys[7]=size*32+state;
                keys[8]=band*32+state;
                keys[9]=base*4+U(ref!=0)+2*U(ref<0);
            }
            for(auto &id:keys)id=hash32(id*2048+prefix);
            U bank=128+(c*8+band)*4+min(j,3u);
            // The 14 non-DC positions on either axis of the 8x8 DCT
            // have their own weights. k is the decoded zigzag position.
            constexpr uint64_t axes=0x81830c66eULL;
            if(mode==axialMode && ((axes>>k)&1))bank+=128;
            value=value*2+accept(model.mix(next(),bank,keys,cross?10:7,true));
        }
        return value<(1u<<(size-1)) ? int(value)+1-int(1u<<size):int(value);
    }
    void blockAt(U c,U x,U row){
        auto &a=comp[c];
        Block zero{},current{};
        const Block &left=x?a.west[row]:zero, &up=a.north[x];
        U prev=0;
        for(U k=0;k<64;){
            U s=symbol(c,k,prev,current.nz,left,up);
            if(k && !s)break;
            U size=s&15;
            if(k){
                require(size<=10 && (size||s==240));
                k+=s>>4;require(k<64);
                if(size)++current.nz;
            }else require(s<=11);
            int v=amplitude(c,k,size,left.q[k],up.q[k]);
            if(!k){
                a.dcValue+=v;
                v=int(clamp<int64_t>(a.dcValue,-32767,32767));
            }
            current.q[k++]=v;prev=s;
        }
        if(!c)activityY+=current.nz;
        if(c==1 && mode>=chromaMode)cb=current;
        a.previous=current.nz;a.west[row]=a.north[x]=current;
    }
    void run(Bytes &side,Bytes &stream){
        offset=header(reading?side:file);
        require(offset<=file.size());
        if(mode>=chromaMode)require(paired());
        if(reading){
            require(offset==side.size());copy(side.begin(),side.end(),file.begin());
        }else side.assign(file.begin(),file.begin()+offset);
        U cols=(width+8*maxH-1)/(8*maxH),rows=(height+8*maxV-1)/(8*maxV);
        U blocks=0;
        for(U c=0;c<channels;c++){
            auto &a=comp[c];a.north.resize(cols*a.h);blocks+=a.h*a.v;
        }
        require(blocks<=10 && uint64_t(cols)*rows*blocks<=4*file.size());
        U restart=0;
        for(U u=0;u<rows*cols;u++){
            activityY=0;
            if(interval && u && u%interval==0){
                align();literal(255);literal(208+(restart++%8));
                for(auto &a:comp)a.dcValue=0;
            }
            for(U c=0;c<channels;c++){
                auto &a=comp[c];
                for(U dy=0;dy<a.v;dy++)for(U dx=0;dx<a.h;dx++)
                    blockAt(c,(u%cols)*a.h+dx,dy);
            }
        }
        align();literal(255);literal(217);
        require(offset==file.size());
        model.end(stream);
    }
};
}
