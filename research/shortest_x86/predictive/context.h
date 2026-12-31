// State is taken just before the current prediction, in teacher event order.
struct Context {
    unsigned hist=0, misses=0, prev=0, time=0, pressure=0;
    void update(unsigned p, unsigned y) {
        hist=2*hist+y;
        misses=2*misses+(y^(p>>14));
        pressure=pressure-(pressure>>6)+(y?p:32767-p);
        prev=p;
        ++time;
    }
    unsigned key(unsigned feature, unsigned p, unsigned file, unsigned bit) const {
        unsigned sign=p>>14, agree=sign?hist:~hist;
        switch(feature) {
          case 0: return file;
          case 1: return bit;
          case 2: return (1u<<bit)+(hist&((1u<<bit)-1));
          case 3: return misses&255;
          case 4: return (p>>7);
          case 5: return (prev>>7);
          case 6: return (sign?prev:32767-prev)>>7;
          case 7: return agree&255;
          case 8: return pressure>>13;
          case 9: return (time>>17)&255;
          case 10: return __builtin_popcount(misses);
          case 11: return (file<<4)+(p>>11);
          case 12: return ((hist>>bit)&255);
          case 13: return ((agree>>7)&1)*128+(p>>8);
          case 14: return ((misses&7)<<5)+(p>>10);
          case 15: return (bit<<5)+(p>>10);
          case 16: return file<10 ? 0 : ((hist>>bit)&255);
          case 17: return file>=10 ? 0 : ((hist>>bit)&255);
          case 18: return ((hist>>(bit+8))&255);
          case 19: return ((hist>>(bit+16))&255);
          case 20: return (hist>>bit)&((1u<<(8-bit))-1);
          case 21: return (file<<4)+bit;
          case 22: return ((hist>>bit)^((hist>>(bit+8))))&255;
          default: return ((hist>>bit)+(hist>>(bit+8)))&255;
        }
    }
    static unsigned adjust(unsigned p,int step,bool folded) {
        int delta=int((p*(32767-p))>>15)*step/128;
        return folded && p>=16384 ? p-delta : p+delta;
    }
};
