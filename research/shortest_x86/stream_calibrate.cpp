#include "interval.h"
struct Row {uint16_t p; uint8_t f,y;};
static Row rows[18022496];
// Measure complete streams, including E3 termination. Switches depend
// only on file number and probability prior to the current decision.
static unsigned adjust(unsigned p,int f,int mode){
    if(mode==0)return p;
    unsigned m=p>=16384?32767-p:p;
    int q=m;
    if(f<10 && (mode&1) && m<=3 && m) q--;
    if(f<10 && (mode&2) && m>=16 && m<128) q+=m>>3;
    if(f>=10 && (mode&4)) {
        if(m>=32 && m<64)q+=m>>3;
        if(m>=8192)q+=(16384-m)>>5;
    }
    return p>=16384?32767-q:q;
}
int main(){
 if(fread(rows,sizeof(Row),18022496,stdin)!=18022496 || getchar()!=EOF)return 1;
 uint8_t side[4];
 if(fread(side,1,4,fopen("wrap","rb"))!=4)return 2;
 for(int mode=0;mode<8;mode++){
    Coder ac;
    int prev=-1;
    printf("%d",mode);
    for(auto v:rows){
        if(v.f!=prev){
            printf(" %zu",ac.data.size());
            prev=v.f;
        }
        ac.add(adjust(v.p,v.f,mode),v.y);
    }
    char file[]="main0"; file[4]+=mode;
    ac.finish(file);
    Reader rd;
    rd.init(file,side);
    for(auto v:rows)if(rd.read(adjust(v.p,v.f,mode))!=v.y)return 3;
    printf(" %zu\n",ac.data.size());fflush(stdout);
 }
}
