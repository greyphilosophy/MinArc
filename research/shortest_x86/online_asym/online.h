// Both encoder and standalone decoder execute the same integer transition.
// Bank=0 raw confidence, 1 direction, 2 byte phase, 3 history, 4 misses.
template<unsigned Bank, unsigned Shift, unsigned Rate, bool Separate, bool Relative>
struct OnlineAsym {
    static constexpr unsigned lanes = Bank == 0 ? 1 : Bank == 1 ? 2 : 8;
    static constexpr unsigned buckets = 16384u >> Shift;
    static constexpr unsigned capacity = lanes*buckets*(1+Separate);
    int state[capacity] = {};
    unsigned history = 0, last = 0, cell, side, q;

    unsigned forecast(unsigned p) {
        side = p >> 14;
        unsigned low = side ? 32767-p : p;
        unsigned lane = Bank == 1 ? (low < last) : history & (lanes-1);
        last = low;
        cell = (lane*(1+Separate) + (Separate ? side : 0))*buckets + (low >> Shift);
        int s = state[cell];
        // Round to nearest, with ties toward positive infinity.
        int delta;
        if (Relative) {
            long long scaled = (long long)s*(low+1);
            delta = int((scaled + (1LL << (Rate-1))) >> Rate);
        } else {
            delta = (s + (1 << (Rate-15))) >> (Rate-14);
        }
        int v = int(low)+delta;
        q = v < 0 ? 0 : v > 32767 ? 32767 : unsigned(v);
        return side ? 32767-q : q;
    }

    void learn(unsigned y) {
        unsigned miss = y ^ side;
        int s = state[cell] + (int(miss)<<16) - int(2*q+1);
        constexpr int limit = 1<<27;
        state[cell] = s < -limit ? -limit : s > limit ? limit : s;
        if (Bank == 2) ++history;
        if (Bank >= 3) history = 2*history + (Bank == 3 ? y : miss);
    }
};
