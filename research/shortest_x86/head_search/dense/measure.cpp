#ifdef NDEBUG
#error Forecast validation requires assertions
#endif
#define MINARC_COLLECT_ONLY
#include "quant/envelope.cpp"
#include <iostream>
using namespace std;
static Row alt[N], best12[N], joint[N];
unsigned q(Row r) {
    return loss[r.y ? r.p : 32767 - r.p];
}
bool skip(unsigned i) {
    return i >= first && implied[(i - first) / 8];
}
void readRows(const char*path) {
    FILE*f = fopen(path, "rb");
    assert(f && fread(alt, 4, N, f) == N && getc(f) == EOF);
    fclose(f);
    for (unsigned i = 0; i < N; i++)assert(alt[i].p < 32768 && alt[i].file == trace[i].file && alt[i].y == trace[i].y);
}
struct Result {
    U charge = 0, gain = 0, harm = 0, shared = 0, severe = 0;
    unsigned wins = 0, rescued = 0;
    U byFile[12] = {};
    Coder main, oracle;
    void score(Row *source) {
        unsigned count = 0;
        for (unsigned i = 0; i < N; i++) {
            if (skip(i))continue;
            Row a = source[i], old = best12[i];
            assert(a.file < 12);
            count++;
            unsigned x = q(a), y = q(old);
            charge += x;
            main.add(a.p, a.y);
            oracle.add(x < y ? a.p : old.p, a.y);
            if (x < y) {
                wins++;
                gain += y - x;
                byFile[a.file] += y - x;
                if ((old.y ? old.p : 32767 - old.p) < 16384) {
                    shared += y - x;
                    rescued += (a.y ? a.p : 32767 - a.p) >= 16384;
                }
                if ((old.y ? old.p : 32767 - old.p) < 2048)severe += y - x;
            } else harm += x - y;
        }
        assert(count == 18014432 && charge + gain == 62547020749018ULL + harm);
        main.finish("candidate.main");
        oracle.finish("hindsight.main");
        Reader r, h;
        const uint8_t tail[4] = {};
        r.init("candidate.main", tail);
        h.init("hindsight.main", tail);
        for (unsigned i = 0; i < N; i++) {
            if (skip(i))continue;
            Row a = source[i], old = best12[i];
            assert(r.read(a.p) == a.y);
            assert(h.read(q(a) < q(old) ? a.p : old.p) == a.y);
        }
        assert(charge <= U(main.data.size()) << 27);
        assert(62547020749018ULL - gain <= U(oracle.data.size()) << 27);
        cout << charge << " " << gain << " " << harm << " " << shared << " " << severe << " " << wins << " " << rescued << " " << main.data.size() << " " << oracle.data.size();
        for (auto v : byFile)cout << " " << v;
        cout << endl;
    }
};
int main(int argc, char**argv) {
    assert(argc == 20);
    load();
    for (unsigned p = 0; p < 32768; p++)loss[p] = cost(2 * p + 1);
    for (unsigned p = 1; p < 32768; p++)assert(loss[p - 1] > loss[p]);
    copy(trace, trace + N, best12);
    for (int j = 1; j < 12; j++) {
        readRows(argv[j]);
        for (unsigned i = 0; i < N; i++)if (q(alt[i]) < q(best12[i]))best12[i] = alt[i];
    }
    U total = 0;
    unsigned wrong = 0, bad = 0;
    for (unsigned i = 0; i < N; i++)if (!skip(i)) {
            auto t = best12[i];
            total += q(t);
            auto p = t.y ? t.p : 32767 - t.p;
            wrong += p < 16384;
            bad += p < 2048;
        }
    assert(total == 62547020749018ULL && wrong == 1162617 && bad == 70694);
    Result{}.score(best12);
    for (int j = 12; j < 20; j++) {
        readRows(argv[j]);
        Result{}.score(alt);
        for (unsigned i = 0; i < N; i++)if (j == 12 || q(alt[i]) < q(joint[i]))joint[i] = alt[i];
    }
    Result{}.score(joint);
}
