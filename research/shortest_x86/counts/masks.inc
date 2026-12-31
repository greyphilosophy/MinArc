static Z masks[32];
static float speed;
#define PREFIX_RATE speed
#define PREFIX_ALPHA .11f
#define PREFIX_PRIOR .014f
#define PREFIX_WIDTH 32
#define MASKED_HISTORY(k,v) ((k)==slot ? (Z)__builtin_popcountl(v) - (difference ? __builtin_popcount(history&255) : 0) : (v))
