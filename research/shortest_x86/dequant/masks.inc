static Z masks[32];
static float speed;
static U walsh;
#define PREFIX_RATE speed
#define PREFIX_ALPHA .05f
#define PREFIX_PRIOR .014f
#define PREFIX_WIDTH 32
#define MASKED_HISTORY(k,v) ((k)==14 && walsh ? (Z)__builtin_parityl(v) : (v))
