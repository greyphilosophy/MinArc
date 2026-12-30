// Optional progress hook for the existing native encoder. The ordinary
// outcomes binary and freestanding reader have no cutoff or new wire fields.
#include "../../core/codec.h"

static W allowance;
template<class Grids> void progress(const Grids& grids, U n, U i, int k) {
    if (k!=7 || ((i+1)%4096 && i+1!=n)) return;
    // Completed rows no longer change. Each grid is scanned incrementally.
    static array<W,5> settled{};
    static array<U,5> done{};
    W best = ~W(0);
    for (U g=0;g<grids.size();g++) {
        const auto& grid=grids[g];
        W rows=(n+grid.width-1)/grid.width;
        W bits=33+3*rows; // 32 lookahead, first extra tag bit, tag + two close bits
        for (U r=done[g];r<grid.rows.size();r++) {
            W rowMin=~W(0);
            for (const auto& a:grid.rows[r])
                rowMin=min(rowMin,a.b.pos+a.pending);
            if (r+1==grid.rows.size() && (i+1)%grid.width)
                bits+=rowMin;
            else {
                settled[g]+=rowMin;
                ++done[g];
            }
        }
        best=min(best,bits+settled[g]);
    }
    W bytes=11+(n+32767)/32768+(best+7)/8;
    if (bytes>allowance) {
        cout<<i+1<<" "<<bytes<<endl;
        exit(3);
    }
}
#define MINARC_GRID_PROGRESS progress
#define main outcome_main
#include "../../core/outcome/main.cpp"
#undef main

int main(int argc,char** argv) {
    if (argc!=7) return 2;
    allowance=stoull(argv[6]);
    return outcome_main(6,argv);
}
