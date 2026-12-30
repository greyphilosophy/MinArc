#include "predict.hpp"

template<bool decode> void process(U length, bool calibrated = true) {
    vector<B> input(istreambuf_iterator<char>(cin), {});
    AC coder;
    if constexpr (decode) {
        coder.b.v = move(input);
        coder.x = coder.b.get(32);
    } else if (input.size() != length) throw runtime_error("length mismatch");
    vector<B> data(length);
    U capacity = 1u<<16;
    while (capacity < length*32 && capacity < (1u<<24)) capacity *= 2;
    Predictor model(capacity);
    model.run(data, 0, calibrated, [&](U i, int bit, U, U prediction, U errorP, U, U) {
        U actual=0;
        if constexpr (!decode) actual=(input[i]>>bit)&1;
        return coder.code<decode>(errorP, actual^prediction);
    });
    if constexpr (decode) coder.check_end();
    else coder.finish();
    auto &result = decode ? data : coder.b.v;
    cout.write(reinterpret_cast<const char*>(result.data()), result.size());
}

int main(int argc, char **argv) try {
    if (argc!=3) return 2;
    auto n=stoul(argv[2]);
    if (!n || n>block) return 2;
    if (string(argv[1])=="decode") process<true>(n);
    else if (string(argv[1])=="encode") process<false>(n);
    // Size ablation only. These streams are never emitted by the archive CLI.
    else if (string(argv[1])=="baseline") process<false>(n,false);
    else return 2;
    return cout ? 0 : 1;
} catch (const exception &e) {
    cerr<<e.what()<<'\n';
    return 1;
}
