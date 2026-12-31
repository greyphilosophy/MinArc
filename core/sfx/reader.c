#include "write.h"
#include "model.h"
#ifdef GUILD
#include "guild.h"
#endif
extern const byte packet[];
#ifdef NUM_WIDTH
#define BODY (LENGTH+8*NUM_WIDTH)
#else
#define BODY LENGTH
#endif
static byte output[BODY];
#ifdef NUM_WIDTH
#include "numerical.h"
#endif

__attribute__((noreturn)) void start(void) {
    const byte *data=output;
#if defined(LITERAL)
    data=packet;
#elif defined(PERIOD)
    for (word i=0;i<LENGTH;i++) output[i]=packet[i%PERIOD];
#elif defined(LZ)
    const byte *p=packet;
    for (word i=0;i<BODY;) {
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
    model(output,BODY,packet,MASK,DELTA);
#endif
#ifdef GUILD
    for (word pos=0;pos+8192<=LENGTH;pos+=8192) {
        GUILD
    }
#endif
#ifdef NUM_WIDTH
    numerical(output+8*NUM_WIDTH);
    data=restored;
#endif
    emit_bytes(data);
}
