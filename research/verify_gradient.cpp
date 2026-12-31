// Independent weight update implementation using the existing range coder.
// Reprice every logged offer and check the whole winning packet.
#include "../core/joint_src/predict.h"
int main(int argc,char **argv){
    require(argc==4);
    ifstream log(argv[2]);
    string line;
    ifstream trace(argv[1],ios::binary|ios::ate);
    require(trace && trace.tellg()>0 && trace.tellg()<=1<<28 && trace.tellg()%32==0);
    vector<U> events(size_t(trace.tellg())/4);
    trace.seekg(0);
    require(bool(trace.read((char*)events.data(),events.size()*4)));
    Bytes best;
    int seen=0;
    while(getline(log,line)){
        istringstream row(line);
        string label;row>>label;
        if(label!="learned")continue;
        int pass,rate[6];U size;
        row>>pass;require(pass==seen++);
        for(int &v:rate)require(bool(row>>v) && v>=0 && v<=255);
        require(bool(row>>size));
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
        require(body.size()==size);
        if(best.empty()||size+7<best.size()){
            best={17};
            for(int v:rate)best.push_back(v);
            best.insert(best.end(),body.begin(),body.end());
        }
    }
    ifstream file(argv[3],ios::binary);
    Bytes actual((istreambuf_iterator<char>(file)),{});
    require(seen==5 && actual==best);
    cout<<seen<<" prices and winning model bytes verified\n";
}
