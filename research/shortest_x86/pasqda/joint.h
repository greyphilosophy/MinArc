using Init = void (*)();
extern "C" Init initBegin[], initEnd[];
extern "C" __attribute__((noreturn, force_align_arg_pointer)) void start() {
  for (Init *f = initBegin; f != initEnd; f++)
    (*f)();

  char *q=words;
  for(int iw=0;iw<224;iw++){dx[iw]=q;while(*q++);}
  const U8 *p=packed;
  const U3 probs[]={au,bu,cu,du};
  for(int i=0;i<256;i++){
    auto &a=t[i];
    a.n0=*p++;a.n1=*p++;a.s0=*p++;a.s1=*p++;
    if(i>=214){int h=*p++;a.n0+=(h&3)*256;a.n1+=(h>>2&3)*256;a.p0=probs[h>>4&3];a.p1=probs[h>>6];}
  }
  memcpy(bb,packet_end-5702,5702);
  for(int i=0;i<5;i++)k=k*256+bb[sp++];
  for(int i=0;i<4095;i++)sm[i]=int(64*log((i+.5)/(4095.5-i))+512);
  sm[4095]=1023;sm[0]=0;
  e=new Der();
  for(auto &row:table){
    ss=row[0];dst=row[1];
    if(fnu>12)picModel=new PicModel();
    decode(ss);
    if(++fnu==2)e->por.charModel.sn();
    if (dst != row[1] + row[0])
      exit(4);
  }
  for (Z i = 0; i < sizeof output;) {
    long r;
    asm volatile("syscall"
                 : "=a"(r)
                 : "a"(1L), "D"(1L), "S"(output + i), "d"(sizeof output - i)
                 : "rcx", "r11", "memory");
    if (r == -4)
      continue;
    if (r <= 0)
      exit(5);
    i += r;
  }
  exit(0);
}
