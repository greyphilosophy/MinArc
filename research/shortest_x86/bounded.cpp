// Same forward model and bitstream as core/online.cpp. Stop when even
// a zero-cost suffix cannot meet the inclusive byte allowance.
#include "../../core/codec.h"
#include "../../core/online_model.h"

struct Exhausted {};
struct Bounded : AC {
    W cap, decisions = 0;
    W floorBytes() const { return (b.pos + pending + 34 + 7) / 8; }
    template<bool dec> U code(U p, U bit) {
        static_assert(!dec);
        auto result = AC::code<false>(p,bit);
        ++decisions;
        if (floorBytes() > cap) throw Exhausted{};
        return result;
    }
};

int main(int argc, char **argv) {
    if (argc!=3) return 2;
    W n = stoull(argv[1]);
    if (!n || n>block) return 2;
    Bounded ac;
    ac.cap = stoull(argv[2]);
    vector<B> data(pad+n);
    if (!cin.read(reinterpret_cast<char*>(data.data()+pad),n)) return 2;
    tables();
    vector<Cell> cells(1<<25);
    vector<U> last(1<<21);
    try {
        online_model<false>(data,ac,cells,last);
    } catch (const Exhausted&) {
        cout << ac.decisions << " " << ac.floorBytes() << "\n";
        return 3;
    }
    auto expected = ac.floorBytes();
    ac.finish();
    if (expected!=ac.b.v.size() || expected>ac.cap) return 2;
    cout.write(reinterpret_cast<char*>(ac.b.v.data()),ac.b.v.size());
    return !cout.flush();
}
