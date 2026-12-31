#pragma once
#include "image_jpeg.h"

namespace image {
// Keep the marker segments in the side stream. The entropy stream is
// the original sequence of coded decisions, including fill bits. Previous
// scans supply a causal coefficient grid for successive approximation.
struct Progressive : Scan {
    using Scan::Scan;
    struct Tile {
        int q[64]{};
        U nonzero=0;
    } blank;
    struct Grid {
        vector<Tile> data;
        U stride=0;
        int plane[64];
    } grid[3];
    U cols=0,rows=0,first=0,last=0,hi=0,lo=0,eob=0,scans=0,prior=0;
    bool aligned() const {return channels==3 && maxH==1 && maxV==1;}
    U component=0,slot=0;
    Tile *cur=nullptr,*west=nullptr,*north=nullptr;
    void setup(){
        if(mode!=progressiveMode)require(aligned());
        cols=(width+8*maxH-1)/(8*maxH);
        rows=(height+8*maxV-1)/(8*maxV);
        U total=0;
        for(U c=0;c<channels;c++)total+=comp[c].h*comp[c].v;
        W blocks=W(cols)*rows*total;
        require(total<=10 && blocks<=(1u<<19) && blocks<=8*file.size());
        for(U c=0;c<channels;c++){
            auto &g=grid[c];
            g.stride=cols*comp[c].h;
            g.data.resize(g.stride*rows*comp[c].v);
            fill_n(g.plane,64,-1);
        }
    }
    // Histories refer to the same position in neighbouring 8x8 blocks,
    // the preceding scan of this block, and already decoded symbols.
    U decision(U family,U k,U path){
        int l=west->q[k],t=north->q[k],q=cur->q[k];
        U band=magnitude(k),activity=magnitude(west->nonzero+north->nonzero);
        U prefix=family*65537+path;
        U mag=magnitude(l)+16*magnitude(t);
        U signs=(l>0)+2*(t>0)+4*(l!=0)+8*(t!=0)+16*(q<0);
        U sig=(!!l)+2*(!!t)+4*(!!q);
        U g=(component!=0)+2*(hi!=0)+4*(first!=0);
        Model::Key ids={0,g,band*8+g,k*8+g,prior*8+g,
            activity+8*band+64*g,cur->nonzero+64*g,
            mag*8+g,signs+32*band+256*g,sig+8*k+512*g};
        if(mode!=progressiveMode && component){
            // A not-yet-visited band contributes zeros. Use the same
            // block index only on grids with identical sampling.
            const Tile &ref=grid[mode==lumaMode?0:3-component].data[slot];
            int cross=ref.q[k];
            U level=magnitude(ref.nonzero),prev=2*U(magnitude(cross))+(cross<0);
            ids[4]=level+8*band+64*g;
            ids[7]=prev+64*k+4096*g;
            if(mode==sharedGridMode){
                const Tile &lum=grid[0].data[slot];
                ids[5]=magnitude(lum.nonzero)+8*level+64*g;
                ids[8]=prev+64*U(magnitude(lum.q[k]))+2048*g;
            }
        }
        for(auto &id:ids)id=hash32(id*0x9e3779b9u+prefix);
        return accept(model.mix(next(),family*64+g*8+band,ids,10,true));
    }
    U codeword(U k){
        auto &a=comp[component];
        auto &tree=ht[first?a.ac:a.dc];
        U bits=0;
        for(U d=1;d<=16;d++){
            bits=2*bits+decision(0,k,(1u<<(d-1))+bits);
            U r=bits-tree.start[d];
            if(r<tree.count[d])return prior=tree.symbol[tree.base[d]+r];
        }
        throw runtime_error("bad progressive Huffman prefix");
    }
    int signedValue(U k,U n){
        if(!n)return 0;
        U bits=0;
        for(U j=0;j<n;j++)
            bits=2*bits+decision(1,k,(n<<12)+(1u<<j)+bits);
        return int(bits)-(bits<(1u<<(n-1))?int((1u<<n)-1):0);
    }
    void refine(U k){
        int &v=cur->q[k];
        U correction=decision(2,k,min(15,magnitude(v)));
        v+=(v<0?-1:1)*int(correction<<lo);
    }
    void acBand(){
        U k=first;
        while(k<=last && !eob){
            U s=codeword(k),z=s>>4,n=s&15;
            if(!n && z<15){
                eob=1;
                for(U j=0;j<z;j++)eob=2*eob+direct();
                break;
            }
            require(n<=10 && (!hi || n<=1));
            int fresh=signedValue(k,n)*int(1u<<lo);
            // ZRL consumes sixteen zero positions. A nonzero symbol
            // inserts a new coefficient at the last consumed position.
            U todo=z+1;
            while(todo){
                require(k<=last);
                if(cur->q[k]){
                    require(hi);
                    refine(k);
                }else if(!--todo && n){
                    cur->q[k]=fresh;
                    ++cur->nonzero;
                }
                ++k;
            }
        }
        if(eob){
            if(hi)for(;k<=last;k++)if(cur->q[k])refine(k);
            --eob;
        }
    }
    void tile(U c,U x,U y){
        component=c;
        auto &g=grid[c];
        require(x<g.stride && y<rows*comp[c].v);
        slot=y*g.stride+x;
        cur=&g.data[slot];
        north=y?cur-g.stride:&blank;
        west=x?cur-1:&blank;
        if(first)acBand();
        else if(hi){
            // DC refinement adds the low bit in two's complement.
            int v=cur->q[0];
            U adj=(west->q[0]==v)+2*(north->q[0]==v)+4*(west->q[0]==north->q[0]);
            cur->q[0]+=int(decision(3,0,adj)<<lo);
        }else{
            U n=codeword(0);
            require(n<=11);
            auto &dc=comp[c].dcValue;
            dc+=signedValue(0,n);
            require(-32768<=dc && dc<=32767);
            cur->q[0]=int(dc)*int(1u<<lo);
        }
    }
    void scan(const Bytes &h,U j,U end){
        require(channels && j<end && ++scans<=128);
        U count=h[j++],order[3]{};
        require(count && count<=channels && end==j+2*count+3);
        for(U i=0;i<count;i++){
            U c=0;
            while(c<channels && comp[c].id!=h[j])++c;
            ++j;
            require(c<channels && !(h[j]&0xcc));
            for(U t=0;t<i;t++)require(c!=order[t]);
            order[i]=c;
            comp[c].dc=h[j]>>4;
            comp[c].ac=4+(h[j++]&15);
            comp[c].dcValue=0;
        }
        first=h[j];last=h[j+1];hi=h[j+2]>>4;lo=h[j+2]&15;
        require(first<=last && last<64 && (first?count==1:last==0));
        require(lo<=13 && hi<=13 && (!hi || hi==lo+1));
        for(U i=0;i<count;i++){
            auto &g=grid[order[i]];
            if(first)require(g.plane[0]>=0);
            for(U k=first;k<=last;k++){
                require(g.plane[k]==(hi?int(hi):-1));
                g.plane[k]=int(lo);
            }
        }
        auto &single=comp[order[0]];
        U nx=count>1?cols:(width*single.h+8*maxH-1)/(8*maxH);
        U ny=count>1?rows:(height*single.v+8*maxV-1)/(8*maxV);
        U restart=0;
        eob=prior=0;
        for(U u=0;u<nx*ny;u++){
            if(interval && u && !(u%interval)){
                require(!eob);
                align();literal(255);literal(208+(restart++%8));
                for(auto &a:comp)a.dcValue=0;
                prior=0;
            }
            if(count==1)tile(order[0],u%nx,u/nx);
            else for(U i=0;i<count;i++){
                U c=order[i];
                auto &a=comp[c];
                for(U dy=0;dy<a.v;dy++)for(U dx=0;dx<a.h;dx++)
                    tile(c,(u%nx)*a.h+dx,(u/nx)*a.v+dy);
            }
        }
        require(!eob);
        align();
    }
    void run(Bytes &side,Bytes &stream){
        const Bytes &src=reading?side:file;
        U pos=0;
        auto segment=[&](U len){
            require(len<=src.size()-pos && len<=file.size()-offset);
            if(reading)copy_n(src.begin()+pos,len,file.begin()+offset);
            else side.insert(side.end(),src.begin()+pos,src.begin()+pos+len);
            offset+=len;pos+=len;
        };
        require(src.size()>=2 && src[0]==255 && src[1]==216);
        segment(2);
        for(;;){
            if(!reading)pos=offset;
            require(pos+2<=src.size() && src[pos]==255);
            U m=src[pos+1];
            if(m==217){
                require(scans && pos+2==src.size());
                for(U c=0;c<channels;c++)require(grid[c].plane[0]>=0);
                segment(2);break;
            }
            require(pos+4<=src.size());
            U j=pos+4,end=pos+2+256*src[pos+2]+src[pos+3];
            require(j<=end && end<=src.size());
            segment(end-pos);
            if(m==194){frame(src,j,end);setup();}
            else if(m==196)tablesFrom(src,j,end);
            else if(m==221){require(j+2==end);interval=256*src[j]+src[j+1];}
            else if(m==218)scan(src,j,end);
            else require(m==219 || m==254 || (m>=224 && m<=239));
        }
        require(offset==file.size());
        model.end(stream);
    }
};
}
