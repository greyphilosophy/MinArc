// One causal probability correction per confidence/feature cell.
// OCM1 always trains on the reconstructed bit, never on the coded error.
struct Calibration {
    struct Bin { U expected, observed, count; };
    Bin bins[2*16*8*2];
    U hist, pos;
    template<int mode, bool decode, class Coder>
    U step(Coder& coder, U q, U bit) {
        U high = q > 32768, p = high ? 65536-q : q;
        U feature = 0;
        if constexpr (mode==2) feature = (hist ^ (hist>>7)) & 1;
        if constexpr (mode>=4) {
            constexpr U mask = mode==4 ? 3 : mode==5 ? 129 : mode==6 ? 257 : 0x10101;
            feature = __builtin_parity(hist & mask);
        }
        // Modes 3+ pool complementary bit probabilities.
        U side = mode<3 ? high : 0;
        U bucket = 31-__builtin_clz(p|1);
        Bin& bin = bins[(((side*16+bucket)*8+(pos&7))*2)+feature];
        constexpr U prior = 16*65536;
        U adjusted = U(W(p)*(prior+bin.observed)/(prior+bin.expected));
        adjusted = clamp(adjusted, max(1u,p/2), min(65535u,2*p+1));
        U err = coder.template code<decode>(adjusted<<14,bit^high);
        bin.expected += p;
        bin.observed += err<<16;
        if (++bin.count==4096) {
            bin.expected >>= 1;
            bin.observed >>= 1;
            bin.count >>= 1;
        }
        hist = hist*2+err;
        ++pos;
        return err^high;
    }
};
