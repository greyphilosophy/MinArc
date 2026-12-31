#pragma once
#include "modes.h"
#include "image_bitmap.h"
#include "image_progressive.h"

namespace image {
// Walk segment lengths so that a frame signature inside an APP payload
// cannot select the scan process.
inline bool progressive(const Bytes &raw){
    for(size_t i=2;i+4<=raw.size();){
        require(raw[i]==255);
        U marker=raw[i+1];
        if(marker==194 || marker==192)return marker==194;
        require(marker!=218 && marker!=217);
        U len=256*raw[i+2]+raw[i+3];
        require(len>=2);
        i+=len+2;
    }
    throw runtime_error("missing JPEG frame");
}

// The first JPEG pass also reports whether the frame can use the
// additional cross-component contexts. Each decoder checks independently.
inline bool transcode(Bytes &file,Bytes &side,Bytes &stream,U mode,bool dec){
    if(mode==progressiveMode || mode==lumaMode || mode==sharedGridMode){
        Progressive scan(file,stream,mode,dec);
        scan.run(side,stream);
        return scan.aligned();
    }
    if((mode>=jpegMode && mode<=coefficientMode) || (mode>=chromaMode && mode<=axialMode)){
        Scan scan(file,stream,mode,dec);
        scan.run(side,stream);
        return scan.paired();
    }
    bitmap(file,side,stream,mode,dec);
    return false;
}

inline Bytes restore(Bytes packet,U n,U w,U mode){
    require(n && n<=limit && (mode==patchMode || jx::wholeImage(mode)));
    Bytes out(n);
    if(mode==patchMode){
        require(jx::raster(n,w) && packet.size()>=4);
        Bytes empty;
        readPage::raster::run(out.data(),n,w,packet.data(),packet.data()+packet.size(),empty,true);
    }else{
        require(!w);
        auto side=split(packet,n);
        transcode(out,side,packet,mode,true);
    }
    return out;
}

#ifndef JX_READ
// The ordinary General winner is immutable. An optional second pass can
// replace independent raster groups, or offer one whole image member.
struct Search {
    const Bytes &raw;
    Bytes best;
    double verifySeconds=0;
    explicit Search(const Bytes &v):raw(v){}
    void verify(const Bytes &src,const Bytes &packet,U width,U mode){
        auto t=clock();
        if(restore(packet,src.size(),width,mode)!=src)
            throw logic_error("image model failed to invert");
        verifySeconds+=double(clock()-t)/CLOCKS_PER_SEC;
    }
    void consider(Bytes candidate){
        if(best.empty() || candidate.size()<best.size())best=move(candidate);
    }
    bool whole(U mode){
        Bytes file=raw,side,stream;
        bool paired=transcode(file,side,stream,mode,false);
        auto payload=join(side,stream);
        verify(raw,payload,0,mode);
        cerr<<"image "<<mode<<" "<<payload.size()+31<<" "<<le(payload,0)+4
            <<" "<<stream.size()<<"\n";
        if(payload.size()>raw.size())return paired;
        Bytes packet={'J','X','0','1'};
        put(packet,raw.size());put(packet,crc32(0,raw.data(),raw.size()));
        packet.push_back(1);put(packet,raw.size());put(packet,0);
        packet.push_back(0);packet.push_back(mode);
        put(packet,raw.size());put(packet,payload.size());
        packet.insert(packet.end(),payload.begin(),payload.end());
        consider(move(packet));
        return paired;
    }
    void patches(const Bytes &prior){
        require(prior.size()>=13 && le(prior,0)==0x3130584a && le(prior,4)==raw.size());
        require(le(prior,8)==crc32(0,raw.data(),raw.size()));
        U count=prior[12],cursor=13+8*count,offset=0;
        require(count && count<=17 && cursor<=prior.size());
        Bytes packet(prior.begin(),prior.begin()+cursor);
        bool changed=false;
        for(U i=0;i<count;i++){
            U n=le(prior,13+8*i),width=le(prior,17+8*i),start=offset;
            require(n && n<=raw.size()-offset);
            offset+=n;
            if(!width)continue;
            U size=le(prior,cursor+6);
            require(size && size<=prior.size()-cursor-10);
            U next=cursor+10+size;
            bool use=false;
            if(width>=8 && n<=limit){
                require(jx::raster(n,width));
                Bytes group(raw.begin()+start,raw.begin()+offset),page=group,trial;
                writePage::raster::run(page.data(),n,width,nullptr,nullptr,trial,true);
                verify(group,trial,width,patchMode);
                cerr<<"patch "<<start<<" "<<n<<" "<<width<<" "<<size<<" "<<trial.size()<<"\n";
                if(trial.size()<size){
                    use=changed=true;
                    packet.push_back(0);packet.push_back(patchMode);put(packet,n);
                    put(packet,trial.size());packet.insert(packet.end(),trial.begin(),trial.end());
                }
            }
            if(!use)packet.insert(packet.end(),prior.begin()+cursor,prior.begin()+next);
            cursor=next;
        }
        require(offset==raw.size());
        if(changed){
            packet.insert(packet.end(),prior.begin()+cursor,prior.end());
            cerr<<"patched "<<packet.size()<<"\n";
            consider(move(packet));
        }
    }
    void run(const Bytes &prior){
        require(raw.size()>=2 && raw.size()<=limit);
        if(!prior.empty())patches(prior);
        try {
            if(raw[0]=='B'&&raw[1]=='M'){
                Bitmap b(raw,raw.size());
                if(b.depth==1)whole(binaryMode);
                else {
                    for(U j=0;j<(b.depth==8?3u:6u);j++)whole(bmpMode+j);
                    if(b.depth==8){
                        whole(screenMode);
                        if(b.offset>=14+le(raw,14)+1024)whole(paletteMode);
                    }else if(repeated(raw,b)){
                        whole(screenMode);
                        whole(screenMode+1);
                    }else if(b.depth==24){
                        for(U j=planeMode;j<=blueMode;j++)whole(j);
                    }
                }
            }
            if(raw[0]==255&&raw[1]==216){
                if(progressive(raw)){
                    if(whole(progressiveMode)){
                        whole(lumaMode);
                        whole(sharedGridMode);
                    }
                }else{
                    whole(jpegMode);
                    whole(jpegMode+1);
                    if(whole(coefficientMode))
                        for(U j=chromaMode;j<=axialMode;j++)whole(j);
                }
            }
        }catch(const runtime_error &){
            // Incomplete chunks, unsupported JPEG coding processes and
            // non-BI_RGB files stay eligible for all ordinary models.
            cerr<<"image declined\n";
        }
        cerr<<"image_verify_s "<<verifySeconds<<"\n";
    }
};
#endif
}
