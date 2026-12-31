#include "write.h"
#include "model.h"
#ifdef GUILD
#include "guild.h"
#endif
extern const byte packet[];
static byte output[LENGTH];

__attribute__((noreturn)) void start(void) {
    const byte *data=output;
#if defined(LITERAL)
    data=packet;
#elif defined(PERIOD)
    for (word i=0;i<LENGTH;i++) output[i]=packet[i%PERIOD];
#elif defined(LZ)
    const byte *p=packet;
    for (word i=0;i<LENGTH;) {
        word tag=*p++;
        if (tag<128) {
            for (word j=0;j<=tag;j++,i++) output[i]=*p++;
        } else {
            word d=p[0]+256*p[1];
            p+=2;
            for (word j=0;j<tag-125;j++,i++) output[i]=output[i-d];
        }
    }
#else
    model(output,LENGTH,packet,MASK,DELTA);
#endif
#ifdef GUILD
    for (word pos=0;pos+8192<=LENGTH;pos+=8192) {
        GUILD
    }
#endif
    emit_bytes(data);
}
