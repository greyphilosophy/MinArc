#include "joint_src/routes.h"
#include "joint_src/adaptive.h"

#include "joint_src/weights.h"
#include "joint_src/images.h"
#include "online_apm.h"

#ifdef FIT_CAPTURE
static const char *argvTrace;
#endif
struct Offer {
    U route=0,mode=3,length=0;
    Bytes data;
    void consider(U r,U m,U len,Bytes bytes){
        cerr<<"price "<<r<<" "<<m<<" "<<bytes.size()<<"\n";
        if(bytes.size()<data.size())*this={r,m,len,move(bytes)};
    }
};

#ifndef JX_READ
static void optimizeStreams(Offer &best,vector<calibration::Event> &events){
    calibration::fit::optimize(events,[&](const calibration::Calibrator &c,Bytes stream){
        auto packet=c.save();
        cerr<<"fitted "<<c.rate<<" "<<c.kind<<" "<<packet.size()<<" "<<stream.size()<<"\n";
        packet.insert(packet.end(),stream.begin(),stream.end());
        best.consider(0,calibration::fittedMode,events.size()/8,move(packet));
    });
}
static Offer choose(const Bytes &raw,U width){
    U n=raw.size();
    Offer best{0,3,n,raw};
    if(width>=8){
        Bytes page=raw,stream;
        writePage::raster::run(page.data(),n,width,nullptr,nullptr,stream);
        best.consider(0,4,n,move(stream));
    }
    // Prune by actual terminated sample bytes. Keep identity OCX1.
    Bytes sample(raw.begin(),raw.begin()+min(n,16384u));
    auto probe=predictAll(sample);
    U base=probe[0].size(),pick=0,minimum=base;
    bool compete=100*min(probe[1].size(),probe[2].size())<99*base;
    cerr<<"probe "<<base<<" "<<probe[1].size()<<" "<<probe[2].size()<<" "<<compete<<"\n";
    if(width<8 && n>=4096){
        if(width==1)minimum=probe[1].size();
        for(U route:{1u,2u,3u,4u,5u,6u,7u}){
            if((route<=3)!=(width==1))continue;
            Bytes v=route==7?dictionary(sample,false,2*n):transform(sample,route,false);
            if(v==sample)continue;
            U size=width==1?ppmCodec(v,v.size(),false).size():onlyExpert(v).size();
            cerr<<"screen "<<route<<" "<<size<<"\n";
            if(size<minimum){minimum=size;pick=route;}
        }
    }
    for(U r:{0u,pick}){
        Bytes v=r==7?dictionary(raw,false,2*n):transform(raw,r,false);
        if(r && (r==7?dictionary(v,true,n):transform(v,r,true))!=raw)continue;
        if(!width && !r && n>=32768){
            auto search=make_unique<calibration::Discovery>();
            vector<calibration::Event> events;
            bool fit=n<=(1u<<23);
            if(fit)events.reserve(8*v.size());
            auto streams=calibration::price(v,search.get(),fit?&events:nullptr);
#ifdef FIT_CAPTURE
            ofstream trace(string(argvTrace)+".events",ios::binary);
            trace.write((char*)events.data(),events.size()*sizeof(events[0]));
            trace.close();require(bool(trace));
#endif
            best.consider(0,0,n,move(streams[0]));
            for(int j=0;j<calibration::count;j++)
                best.consider(0,calibration::first+j,n,move(streams[j+1]));
            require(search->ready);
            for(auto &t:search->finalists)
                best.consider(0,calibration::discoveryMode,n,t.packet());
#ifndef FIT_CAPTURE
            if(fit){
                auto seed=calibration::gradient::optimize(events,[&](Bytes packet){
                    best.consider(0,calibration::gradient::mode,n,move(packet));
                });
                calibration::geometry::optimize(events,seed,[&](U mode,Bytes packet){
                    best.consider(0,mode,n,move(packet));
                });
                calibration::dynamics::optimize(events,[&](U mode,Bytes packet){
                    best.consider(0,mode,n,move(packet));
                });
                optimizeStreams(best,events);
            }
#endif
            if(compete){
                auto alt=predictAll(v);
                for(U m=1;m<3;m++)best.consider(0,m,n,move(alt[m]));
            }
        }else if(!r && sample.size()==n){
            for(U m=0;m<3;m++)best.consider(r,m,n,move(probe[m]));
        }else if(compete){
            auto streams=predictAll(v);
            for(U m=0;m<3;m++)best.consider(r,m,v.size(),move(streams[m]));
        }else best.consider(r,0,v.size(),onlyExpert(v));
        if(!pick)break;
    }
    cerr<<"winner "<<best.route<<" "<<best.mode<<" "<<best.data.size()<<"\n";
    return best;
}

static void encode(const Bytes &src){
    auto plan=refine(src,detect(src));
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

#endif

static Bytes getGroup(istream &in,U n,U w){
    U route=in.get(),mode=in.get(),length=rd(in),size=rd(in);
    require(in && route<=7 && size && size<=n);
    mode=jx::canonical(mode,w);
    bool imageGroup=mode==jx::patch || jx::wholeImage(mode);
    bool learned=(mode>=calibration::first && mode<=jx::gradient) ||
                 mode==jx::geometry || mode==jx::dynamics;
    require(mode<=4 || imageGroup || learned);
    if(imageGroup || learned)
        require(!route && (mode==jx::patch ? jx::raster(n,w) : !w));
    require(length && length<=2*n && (route==7 || length>=n));
    if(route!=4 && route!=5 && route!=7)require(length==n);
    Bytes buf(size);require(bool(in.read((char*)buf.data(),size)));
    if(imageGroup)return image::restore(move(buf),n,w,mode);
    if(learned)return calibration::restore(move(buf),n,mode);
    if(mode==4){
        require(!route&&jx::raster(n,w));
        Bytes out(n),empty;
        readPage::raster::run(out.data(),n,w,buf.data(),buf.data()+size,empty);
        return out;
    }
    if(mode==3){require(!route&&size==n);return buf;}
    Bytes coded=decodeStream(move(buf),length,mode);
    Bytes out=route==7?dictionary(coded,true,n):transform(move(coded),route,true);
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
        require(in&&len&&len<=n-end&&(w<=1||jx::raster(len,w)));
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
#include "forest.h"
// A decoder-only installation can omit core/online and retain OCM1/OCX1.
static void legacy(istream &in,U size){
    char magic[4];require(size>=17 && size<=block+12 && in.read(magic,4) &&
                          (!memcmp(magic,"OCM1",4)||!memcmp(magic,"OCX1",4)||!memcmp(magic,"OCP1",4)||!memcmp(magic,"OCF2",4)||!memcmp(magic,"OCA1",4)));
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
        if(magic[2]=='F'){
            auto context=make_unique<Forest>();
            online_model<true>(out,ac,cells,last,context.get());
        }else if(magic[2]=='P'){
            auto context=make_unique<PaqContexts>();
            online_model<true>(out,ac,cells,last,context.get());
        }else if(magic[2]=='A'){
            online_apm_model<true>(out,ac,cells,last);
        }else online_model<true>(out,ac,cells,last);
        ac.check_end();out.erase(out.begin(),out.begin()+pad);
    }
    require(crc32(0,out.data(),n)==crc);
    cout.write((char*)out.data(),n);
}
#endif

#ifndef FIT_REPLAY
int main(int argc,char **argv)try{
    if(argc!=3)return 2;
    ifstream in(argv[2],ios::binary|ios::ate);
    require(in && in.tellg()>0 && in.tellg()<=block+512);
    U size=in.tellg();in.seekg(0);tables();
#ifndef JX_READ
    if(string(argv[1])=="i"){
        require(size<=image::limit);
        Bytes src(size);require(bool(in.read((char*)src.data(),size)));
        Bytes prior;
        for(int b;(b=cin.get())!=EOF;){
            require(prior.size()<=size+512);
            prior.push_back(B(b));
        }
        image::Search search(src);
        search.run(prior);
        if(!search.best.empty())cout.write((char*)search.best.data(),search.best.size());
    }else if(string(argv[1])=="c"){
        require(size<=block);
        Bytes src(size);require(bool(in.read((char*)src.data(),size)));
#ifdef FIT_CAPTURE
        argvTrace=argv[2];
#endif
        encode(src);
    }else
#else
    if(string(argv[1])=="d" && in.peek()=='O')legacy(in,size);
    else
#endif
    {require(string(argv[1])=="d");decode(in);}
    cout.flush();stats();return !cout;
}catch(const exception &e){cerr<<e.what()<<"\n";return 2;}

#endif
