// Independent Q20 implementation. Share only the terminated arithmetic coder.
#include "../core/joint_src/predict.h"
int main(int argc,char **argv){
    require(argc==4);
    ifstream trace(argv[1],ios::binary|ios::ate),packets(argv[2],ios::binary),
        wire(argv[3],ios::binary);
    require(trace && trace.tellg()>0 && trace.tellg()<=1<<28 && trace.tellg()%32==0);
    vector<U> words(size_t(trace.tellg())/4);
    trace.seekg(0);require(bool(trace.read((char*)words.data(),4*words.size())));
    Bytes best;
    while(packets.peek()!=EOF){
        require(packets.get()==65);
        U n=rd(packets);
        require(n>=10 && n<=(1<<28));
        Bytes packet(n);
        require(bool(packets.read((char*)packet.data(),n)));
        int banks=packet[0];
        require(banks>=1 && banks<=4 && n>=6u+4*banks);
        AC ac;
        vector<array<int,65536>> w(banks);
        U hist=0;
        for(U event:words){
            int q=event%65536,key=(event/65536)%32768,bit=event>>31;
            int pos=(key/256)%8,bin=q/2048,depth=key/16%16;
            int keys[]={int(hist%256)*8+pos,int(hist%4096)*8+pos,int(hist%256)*32+bin,
                        int(hist%65536),key/16%1024*32+bin,depth*4096+int(hist%4096),
                        key%16384,int(hist%32)*256+depth*8+pos};
            int sum=1048576;
            int *active[4];
            for(int i=0;i<banks;i++){
                U k=packet[1+4*i];require(k<8);
                active[i]=&w[i][keys[k]];sum+=*active[i];
            }
            int64_t a=int64_t(q)*clamp(sum,524288,2097152);
            int64_t d=a+(65536LL-q)*1048576;
            int p=clamp(int((131072*a+d)/(2*d)),1,65535);
            ac.code<false>(U(p)*16384,bit);
            for(int i=0;i<banks;i++){
                auto t=packet.data()+4*i;
                int c=abs(q-32768);
                int lr=(32768*t[2]+c*(t[3]-t[2])+16384)/32768;
                int &v=*active[i];
                int step=lr*abs(bit*65536-p)/256;
                int shrink=abs(v)*t[4]/4096;
                v=clamp(v+(bit?step:-step)+(v>0?-shrink:shrink),-524288,524288);
            }
            hist=(hist%32768)*2+bit;
        }
        auto body=finish(ac);
        require(body.size()+4*banks+1==n && equal(body.rbegin(),body.rend(),packet.rbegin()));
        if(best.empty()||n<best.size())best=packet;
        cout<<n<<endl;
    }
    Bytes archive((istreambuf_iterator<char>(wire)),{});
    require(!best.empty() && archive.size()>best.size()+88 &&
        equal(best.rbegin(),best.rend(),archive.rbegin()));
    stats();
}
