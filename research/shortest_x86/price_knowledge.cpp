#define MINARC_CODER_ONLY
#include "pasqda/recode.cpp"
#include "pasqda/validate.cpp"
#include "knowledge.h"
#include "student.inc"
static double loss[2][4096];
int main(int argc,char **argv){
    if(argc!=2)return 1;
    unsigned m=atoi(argv[1]);
    if(m>32)return 2;
    for(int i=0;i<4096;i++){
        loss[1][i]=-__builtin_log2((2*i+1)/8192.);
        loss[0][i]=-__builtin_log2((8191-2*i)/8192.);
    }
    FILE *f=fopen("side.bin","rb");
    uint8_t side[4];
    if(!f || fread(side,1,4,f)!=4 || fclose(f))return 3;
    Coder ac;
    static uint16_t audit[18022496];
    static Student student,check;
    double gain=0;
    int16_t row[6];
    for(auto &record:audit){
        if(fread(row,2,6,stdin)!=6)return 4;
        unsigned p=row[0]>>1,y=row[0]&1,q;
        if(m==32){
            q=student.forecast(p);
            student.learn(y);
        }else{
            int sum=p;
            for(unsigned i=0;i<5;i++)if(m>>i&1)sum+=row[i+1];
            q=bounded(sum);
        }
        gain+=loss[y][p]-loss[y][q];
        ac.add(q,y);
        record=m==32?row[0]:2*q+y;
    }
    if(getchar()!=EOF)return 5;
    ac.finish("main");
    Reader reader;
    reader.init("main",side);
    for(unsigned v:audit){
        unsigned q=m==32?check.forecast(v>>1):v>>1;
        unsigned y=reader.read(q);
        if(y!=(v&1))return 6;
        if(m==32)check.learn(y);
    }
    printf("%.14g\n",gain);
}
