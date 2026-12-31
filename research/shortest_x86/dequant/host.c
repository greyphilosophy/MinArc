// Read only the build-time model parameters, then use the shared MinArc coder.
#define HOST
#define MIX_PREFIX
#define DISCOVERY_MASK
#ifndef LENGTH
#define LENGTH 29544
#endif
#define main encode_prefix
#include "../prefix.c"
#undef main
int main(void) {
    if (fread(masks,8,32,stdin)!=32 || fread(&speed,4,1,stdin)!=1 ||
        fread(&walsh,4,1,stdin)!=1) return 2;
    return encode_prefix();
}
