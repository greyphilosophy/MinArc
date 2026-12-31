// Independent description decoder and integer recurrence. Shares only
// the arithmetic codec with the search (recurrence from verify_gradient).
#include "../core/joint_src/predict.h"

static array<int,6> expand(int mode,Bytes desc){
    array<int,6> rate{};
    if(mode==17){
        require(desc.size()==6);
        copy(desc.begin(),desc.end(),rate.begin());
        return rate;
    }
    require(mode==64 && desc.size()>=1 && desc.size()<=5);
    int tag=desc[0];
    if(tag<64){
        int grid[]={0,1,2,3,4,5,6,7,8,9,10,12,16,24,32,64};
        W payload=0;
        for(size_t i=desc.size()-1;i>0;i--)payload=payload*256+desc[i];
        int bits=0;
        for(int i=0;i<6;i++){
            bool wide=(tag>>i)&1;
            rate[i]=wide?int(payload%256):grid[payload%16];
            int k=wide?8:4;
            bits+=k;payload>>=k;
        }
        require(1+(bits+7)/8==int(desc.size()) && !payload);
    }else if(tag<128){
        require(desc.size()==4);
        for(int i=0;i<6;i++)
            rate[i]=desc[1+i%3]*(i<3?(tag-64)/8:1+tag%8);
    }else{
        require(tag<192);
        U pos=1;
        for(int i=0;i<6;i++)if(tag&(1<<i))rate[i]=desc.at(pos++);
        require(pos==desc.size());
    }
    return rate;
}

int main(int argc,char **argv){
    require(argc==5);
    ifstream log(argv[2]),packets(argv[3],ios::binary),wire(argv[4],ios::binary);
    ifstream trace(argv[1],ios::binary|ios::ate);
    require(trace && trace.tellg()>0 && trace.tellg()<=1<<28 && trace.tellg()%32==0);
    vector<U> events(size_t(trace.tellg())/4);
    trace.seekg(0);
    require(bool(trace.read((char*)events.data(),events.size()*4)));
    string line;
    Bytes best;
    set<array<int,6>> seen;
    while(getline(log,line)){
        istringstream row(line);
        string label,family;
        row>>label;
        if(label!="geometry")continue;
        int mode;
        U side,size;
        require(bool(row>>family>>mode>>side>>size));
        require(packets.get()==mode && rd(packets)==side+size && side<=6);
        Bytes desc(side);
        require(bool(packets.read((char*)desc.data(),side)));
        auto rate=expand(mode,desc);
        for(int v:rate){
            int logged;
            require(bool(row>>logged) && v==logged && v>=0 && v<=255);
        }
        require(seen.insert(rate).second);
        AC coder;
        int weights[6][2048]{};
        for(U word:events){
            int q=word%65536,y=word>>31,index=(word>>16)&32767;
            int b=q/2048,t=(index/256)%8,x=(index/2048)%8;
            int keys[]={t,b,32*((index/16)%16)+b,x*8+t,(index%256)*8+t,32*(8*x+t)+b};
            int m=1048576;
            for(int k=0;k<6;k++)m+=weights[k][keys[k]];
            int64_t a=int64_t(q)*clamp(m,524288,2097152);
            int64_t d=a+(65536LL-q)*1048576;
            int p=clamp(int((131072*a+d)/(2*d)),1,65535);
            coder.code<false>(U(p)*16384,y);
            for(int k=0;k<6;k++){
                int &w=weights[k][keys[k]];
                int step=rate[k]*abs(65536*y-p)/1024;
                w=clamp(w+(y?step:-step),-393216,393216);
            }
        }
        auto body=finish(coder);
        require(size==body.size());
        Bytes stored(size);
        require(bool(packets.read((char*)stored.data(),size)) && stored==body);
        Bytes group{0,B(mode)};
        for(U n:{U(events.size()/8),size+side})
            for(int i=0;i<4;i++)group.push_back(B(n>>(8*i)));
        group.insert(group.end(),desc.begin(),desc.end());
        group.insert(group.end(),body.begin(),body.end());
        if(best.empty() || group.size()<best.size())best=move(group);
    }
    require(!best.empty() && packets.peek()==EOF);
    Bytes archive((istreambuf_iterator<char>(wire)),{});
    // The compact seed improves both controls strictly on these two inputs.
    require(archive.size()>best.size()+88 &&
            equal(best.rbegin(),best.rend(),archive.rbegin()));
    cout<<seen.size()<<" "<<best.size()-10<<"\n";
    stats();
}
