#include "joint_src/routes.h"

struct Offer {
    U route=0,mode=3,length=0;
    Bytes data;
    void consider(U r,U m,U len,Bytes bytes){
        cerr<<"price "<<r<<" "<<m<<" "<<bytes.size()<<"\n";
        if(bytes.size()<data.size())*this={r,m,len,move(bytes)};
    }
};

static Offer choose(const Bytes &raw,U width){
    U n=raw.size();
    Offer best{0,3,n,raw};
    if(width>=8){
        Bytes page=raw,stream;
        writePage::raster::run(page.data(),n,width,nullptr,nullptr,stream);
        best.consider(0,4,n,move(stream));
    }
    // PPM screen on the same prefix. Only the best improving transformation
    // advances alongside identity. Each finalist is priced under all models.
    U pick=0;
    if(width<8 && n>=4096){
        Bytes sample(raw.begin(),raw.begin()+min(n,16384u));
        U minimum=~0u;
        for(U route:{0u,1u,2u,3u,4u,5u,6u}){
            if(route && ((route<=3)!=(width==1)))continue;
            Bytes v=transform(sample,route,false);
            if(route && v==sample)continue;
            U size=ppmCodec(v,v.size(),false).size();
            cerr<<"screen "<<route<<" "<<size<<"\n";
            if(size<minimum){minimum=size;pick=route;}
        }
    }
    for(U r:{0u,pick}){
        Bytes v=transform(raw,r,false);
        if(r && transform(v,r,true)!=raw)continue;
        auto streams=predictAll(v);
        for(U m=0;m<3;m++)best.consider(r,m,v.size(),move(streams[m]));
        if(!pick)break;
    }
    cerr<<"winner "<<best.route<<" "<<best.mode<<" "<<best.data.size()<<"\n";
    return best;
}

static void encode(const Bytes &src){
    auto plan=detect(src);
    Bytes main;
    vector<pair<U,Bytes>> groups;
    for(auto s:plan){
        cerr<<"span "<<s.begin<<" "<<s.end<<" "<<s.width<<"\n";
        if(!s.width)main.insert(main.end(),src.begin()+s.begin,src.begin()+s.end);
        else groups.emplace_back(s.width,Bytes(src.begin()+s.begin,src.begin()+s.end));
    }
    if(!main.empty())groups.emplace_back(0,move(main));
    cout.write("JX01",4);wr(cout,src.size());wr(cout,crc32(0,src.data(),src.size()));
    cout.put(plan.size());
    for(auto s:plan){wr(cout,s.end-s.begin);wr(cout,s.width);}
    for(auto &[w,raw]:groups){
        cerr<<"group "<<w<<" "<<raw.size()<<"\n";
        auto o=choose(raw,w);
        cout.put(o.route);cout.put(o.mode);wr(cout,o.length);wr(cout,o.data.size());
        cout.write((char*)o.data.data(),o.data.size());
    }
}

static Bytes getGroup(istream &in,U n,U w){
    U route=in.get(),mode=in.get(),length=rd(in),size=rd(in);
    require(in && route<=6 && mode<=4 && size && size<=n);
    require(length>=n && length<=2*n);
    if(route!=4 && route!=5)require(length==n);
    Bytes buf(size);require(bool(in.read((char*)buf.data(),size)));
    if(mode==4){
        require(!route&&w>=8&&w<=1024&&n%w==0);
        Bytes out(n),empty;
        readPage::raster::run(out.data(),n,w,buf.data(),buf.data()+size,empty);
        return out;
    }
    if(mode==3){require(!route&&size==n);return buf;}
    Bytes out=transform(decodeStream(move(buf),length,mode),route,true);
    require(out.size()==n);
    return out;
}

static void decode(istream &in){
    char magic[4];require(in.read(magic,4)&&!memcmp(magic,"JX01",4));
    U n=rd(in),crc=rd(in),count=in.get();
    require(n&&n<=block&&count&&count<=17);
    vector<Span> plan;U end=0,plain=0;
    for(U i=0;i<count;i++){
        U len=rd(in),w=rd(in);
        require(in&&len&&len<=n-end&&(w<=1||(w>=8&&w<=1024&&len%w==0)));
        plan.push_back({end,end+len,w});end+=len;
        if(!w)plain+=len;
    }
    require(end==n);
    Bytes output(n);
    for(auto s:plan)if(s.width){
        auto v=getGroup(in,s.end-s.begin,s.width);
        copy(v.begin(),v.end(),output.begin()+s.begin);
    }
    if(plain){
        auto v=getGroup(in,plain,0);U cursor=0;
        for(auto s:plan)if(!s.width){
            copy_n(v.begin()+cursor,s.end-s.begin,output.begin()+s.begin);
            cursor+=s.end-s.begin;
        }
    }
    require(in.peek()==EOF && crc32(0,output.data(),n)==crc);
    cout.write((char*)output.data(),n);
}

#ifdef JX_READ
// A decoder-only installation can omit core/online and retain OCM1/OCX1.
static void legacy(istream &in,U size){
    char magic[4];require(size>=17 && size<=block+12 && in.read(magic,4) &&
                          (!memcmp(magic,"OCM1",4)||!memcmp(magic,"OCX1",4)));
    U n=rd(in),crc=rd(in);
    require(n&&n<=block);
    Bytes packet(size-12);
    require(bool(in.read((char*)packet.data(),packet.size())));
    Bytes out;
    if(magic[2]=='X')out=decodeStream(move(packet),n,0);
    else{
        AC ac;init(ac,move(packet));
        out.resize(pad+n);
        vector<Cell> cells(1<<25);vector<U> last(1<<21);
        online_model<true>(out,ac,cells,last);
        ac.check_end();out.erase(out.begin(),out.begin()+pad);
    }
    require(crc32(0,out.data(),n)==crc);
    cout.write((char*)out.data(),n);
}
#endif

int main(int argc,char **argv)try{
    if(argc!=3)return 2;
    ifstream in(argv[2],ios::binary|ios::ate);
    require(in && in.tellg()>0 && in.tellg()<=block+512);
    U size=in.tellg();in.seekg(0);tables();
#ifndef JX_READ
    if(string(argv[1])=="c"){
        require(size<=block);
        Bytes src(size);require(bool(in.read((char*)src.data(),size)));
        encode(src);
    }else
#else
    if(string(argv[1])=="d" && in.peek()=='O')legacy(in,size);
    else
#endif
    {require(string(argv[1])=="d");decode(in);}
    cout.flush();stats();return !cout;
}catch(const exception &e){cerr<<e.what()<<"\n";return 2;}
