// The encoder and freestanding reader use the same causal residual filter.
// A phase word selects one of two banks. Only the shortest cycle is stored.
template<unsigned Capacity> struct Correction {
    unsigned history = 0, prediction, cell;
    float weight[Capacity] = {}, error;
    unsigned forecast(unsigned p, unsigned mask, unsigned lane, unsigned banks,
                      unsigned shift, unsigned mode) {
        prediction = p >= 16384;
        unsigned low = prediction ? 32767-p : p;
        unsigned bucket = (low >> shift);
        cell = ((history & mask) * (16384u >> shift) + bucket)*banks + lane;
        float q = (low + .5f) / 32768.f;
        float w = weight[cell];
        if (mode == 2 && prediction) w = -w;
        error = q + w*q*(1-q);
        unsigned v = unsigned(error*32768);
        return prediction ? 32767-v : v;
    }
    void learn(unsigned y, float rate, unsigned mode, unsigned mask) {
        unsigned miss = y ^ prediction;
        float e = float(miss)-error;
        if (mode == 2 && prediction) e = -e;
        float w = weight[cell] + rate*e;
        weight[cell] = w < -.875f ? -.875f : w > .875f ? .875f : w;
        history = (2*history + (mode ? y : miss)) & mask;
    }
};
