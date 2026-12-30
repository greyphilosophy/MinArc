// One bit for each space in the normalized stream. Learn the probability
// of a newline from the previous byte and the recovered column.
namespace formatting {
static void run(unsigned char *data,unsigned n,const unsigned char *side){
    unsigned counts[4096][2]={},col=0,lo=0,hi=~0u,code=0;
#ifndef PACK_FIELDS
    for(int j=0;j<4;j++)code=code*256+*side++;
#endif
    for(unsigned i=0;i<n;i++){
        if(data[i]==32 || data[i]==10){
            auto row=counts[(i?data[i-1]:0)*16+(col<120?col/8:15)];
            unsigned p=((1ull+row[0])*65536)/(2+row[0]+row[1]);
            unsigned mid=lo+(((unsigned long)(hi-lo)*p)>>16);
#ifdef PACK_FIELDS
            bool newline=data[i]==10;
#else
            bool newline=code>mid;
            if(newline)data[i]=10;
#endif
            if(newline)lo=mid+1;else hi=mid;
            if(++row[newline]>=32768){row[0]/=2;row[1]/=2;}
            while((lo^hi)<(1u<<24)){
#ifdef PACK_FIELDS
                putchar(lo>>24);
#else
                code=code*256+*side++;
#endif
                lo*=256;hi=hi*256+255;
            }
        }
        col=data[i]==10?0:col+1;
    }
#ifdef PACK_FIELDS
    for(int i=0;i<4;i++,lo<<=8)putchar(lo>>24);
#endif
}
}
