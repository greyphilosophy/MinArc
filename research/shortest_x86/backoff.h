// PPM over the same transformed bytes the reference arithmetic reader sees.
// Contexts are suffixes of the processed string. Count a byte only once at
// the highest order that knows it, then redistribute the escape mass.
namespace backoff {
using U=unsigned;
struct Node {
    U child, sibling;
    unsigned char symbol;
    unsigned short count;
};
static Node trie[1+2252812*(PPM_DEPTH+1)];
struct Model {
    U path[PPM_DEPTH+2]={},live=0,used=0,prefix=1;
    float mass[512];
    void distribute(){
        for(U j=256;j<512;j++)mass[j]=0;
        U unknown=256;
        float left=1;
        for(int k=live;k>=0;k--){
            U head=trie[path[k]].child;
            float sum=0;
            U unique=0;
            for(U j=head;j;j=trie[j].sibling){
                Node &n=trie[j];
                float &v=mass[256+n.symbol];
                if(!v){
                    v=-(2*n.count-1);
                    sum-=v;
                    unique++;
                }
            }
            if(!unique)continue;
            unknown-=unique;
            float escape=unknown?unique*PPM_ESCAPE:0;
            float factor=left/(sum+escape);
            for(U j=head;j;j=trie[j].sibling){
                float &v=mass[256+trie[j].symbol];
                if(v<0)v*=-factor;
            }
            left=factor*escape;
            if(!unknown)break;
        }
        for(U j=256;j<512;j++)if(!mass[j])mass[j]=left/(unknown?unknown:1);
        for(int j=255;j;j--)mass[j]=mass[2*j]+mass[2*j+1];
    }
    U forecast(){
        if(prefix==1)distribute();
        float den=mass[prefix];
        if(den==0)return 2048;
        U q=U(4096*mass[2*prefix+1]/den);
        return q>4095?4095:q;
    }
    void learn(U y){
        prefix=2*prefix+y;
        if(prefix<256)return;
        U byte=prefix-256;
        prefix=1;
        bool update=true;
        for(int k=live;k>=0;k--){
            U &head=trie[path[k]].child;
            U j=head;
            while(j && trie[j].symbol!=byte)j=trie[j].sibling;
            if(!j){
                j=++used;
                trie[j].sibling=head;
                trie[j].symbol=byte;
                head=j;
            }
            if(update){
                auto &count=trie[j].count;
                if(PPM_UPDATE && count)update=false;
                if(count<65535)++count;
            }
            path[k+1]=j;
        }
        if(live<PPM_DEPTH)++live;
    }
};
}
