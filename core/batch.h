constexpr int A=8192;
struct Batch {
 U ix[A],value[A];W hist[A];
 void run(const B *src,U r,U start,U n,U *out){
 U num=0;
 W h=0;for(int k=-8;k<0;k++)h=(h<<8)+src[pad+start/8+k];
 for(U i=0;i+8<=n;i+=8){
 B b=src[pad+(start+i)/8];
 for(int j=0;j<8;j++){
 hist[i+j]=h;value[i+j]=model.t[h&1048575];h=2*h+((b>>(7-j))&1);
 }}
 for(U i=n&~7u;i<n;i++){hist[i]=h;value[i]=model.t[h&1048575];h=h*2+((src[pad+(start+i)/8]>>(7-i%8))&1);}
 for(U i=0;i<n;i++){ix[num]=i;num+=!!(value[i]&LINK);}
 for(int d=20;num;d+=4){
 U m=0;
 for(U k=0;k<num;k++){
 U i=ix[k];U a;
 if(d>=64){U j=pad*8+start+i-d-4;a=(U(src[j/8])*256+src[j/8+1])>>(12-j%8);}
 else a=hist[i]>>d;
 value[i]=model.t[(value[i]^LINK)+(a&15)];
 }
 for(U k=0;k<num;k++){U i=ix[k];ix[m]=i;m+=!!(value[i]&LINK);}
 num=m;
 }
 for(U i=0;i<n;i++){
 U p=value[i],bin=r*64+((start+i)>>23);
 while(p&TEMP){p=model.a[(p^TEMP)+((bin>>9)&1)];bin<<=1;}
 out[i]=p;
 }
 }
};
