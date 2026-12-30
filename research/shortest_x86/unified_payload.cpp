// Fixed predictions, two independent split calculations and E1/E2/E3 updates.
#define MINARC_CODER_ONLY
#include "pasqda/recode.cpp"
#include "pasqda/validate.cpp"
int main(int argc,char** argv){
    if(argc!=3)return 1;
    Reader dec;
    uint8_t lookahead[4]{};
    dec.init(argv[1],lookahead);
    FILE* fp=fopen(argv[2],"rb");
    if(!fp)return 2;
    Coder enc;
    for(int i=0;i<18022496;i++){
        uint16_t v;
        if(fread(&v,2,1,fp)!=1||v>8191)return 3;
        if(dec.read(v/2)!=(v&1))return 4;
        enc.add(v/2,v&1);
        if(enc.lo!=dec.lo||enc.hi!=dec.hi)return 5;
    }
    if(getc(fp)!=EOF||ferror(fp)||fclose(fp))return 6;
    enc.finish("reencoded");
    printf("%zu %u %u %u\n",dec.offset,dec.lo,dec.hi,dec.x);
}
