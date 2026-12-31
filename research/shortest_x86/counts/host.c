#include <stdio.h>
#define MOVING
#define HOST
#define MIX_PREFIX
#define DISCOVERY_MASK
#define LENGTH 30024
#define FILTER_SIZE 25224
static unsigned char source[LENGTH];
static unsigned pos,slot,difference;
#define getchar() (pos<LENGTH?source[pos++]:EOF)
#define main encode
#include "../prefix.c"
#undef main
int main(void){
    if(fread(masks,8,32,stdin)!=32 || fread(&speed,4,1,stdin)!=1 ||
       fread(&slot,4,1,stdin)!=1 || fread(&difference,4,1,stdin)!=1 ||
       fread(source,1,LENGTH,stdin)!=LENGTH)return 1;
    return encode();
}
