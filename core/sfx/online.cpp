// Same OCM1 model as core/online.cpp, with fixed storage and a decode-only
// arithmetic stream. The image specializes the length and omits the MNA frame.
#include <algorithm>
#include <array>
#include <cstdint>
#include "write.h"
using namespace std;
using U=uint32_t; using B=unsigned char; using W=uint64_t;
constexpr U pad=132;
#include "../online_model.h"

extern "C" const B packet[];
static array<Cell,1<<25> cells;
static array<U,1<<21> last;
static array<B,LENGTH+pad> data_bytes;

struct Reader {
    U lo=0,hi=~0u,x=0,pos=0;
    void next() {
        x=x*2+((packet[pos/8]>>(7-pos%8))&1);
        pos++;
    }
    template<bool decode> U code(U p,U) {
        static_assert(decode);
        if (!p || p==(1u<<30)) return p!=0;
        U mid=lo+(((W(hi)-lo+1)*((1u<<30)-p))>>30);
        bool bit=x>=mid;
        if (bit) lo=mid; else hi=mid-1;
        for (;;) {
            if ((lo^hi)>>31) {
                if (!(lo&0x40000000) || (hi&0x40000000)) break;
                lo^=0x40000000; hi^=0x40000000; x^=0x40000000;
            }
            lo*=2; hi=hi*2+1; next();
        }
        return bit;
    }
};

#ifdef ERROR_ROUTE
#include "../../research/discovery/feedback.h"
static Calibration correction;
struct Feedback : Reader {
    template<bool decode> U code(U p,U bit) {
        return correction.step<ERROR_ROUTE,decode>(static_cast<Reader&>(*this),p>>14,bit);
    }
};
#endif

extern "C" __attribute__((noreturn,force_align_arg_pointer)) void start() {
#ifdef ERROR_ROUTE
    Feedback r;
#else
    Reader r;
#endif
    for (int i=0;i<32;i++) r.next();
    tables();
    online_model<true>(data_bytes,r,cells,last);
#ifdef OPERATOR_PLAN
#include "../../research/discovery/inverse.inc"
#endif
    emit_bytes(data_bytes.data()+pad);
}
