#pragma once
// OCA1: OCX1 teacher + experts with exact-range 3-stage interpolated APM/SSE
// calibration in logit space and leaky integer diagonal Fisher step scaling.
// Pure integer, deterministic across platforms, zero external state.
#ifndef GLN_CONTEXT

struct ApmStage {
    int bins;
    vector<U> table; // low 16 bits: Q16 probability in [1, 65535]; high 16: count
    int last_i = 0;

    ApmStage(int contexts, int b) : bins(b), table(size_t(contexts) * size_t(b)) {
        for (int i = 0; i < b; i++) {
            int z = -4096 + (8192 * i) / (b - 1);
            U p = U(clamp(prob[4096 + z], 1, 65535));
            for (int c = 0; c < contexts; c++)
                table[size_t(c) * size_t(b) + size_t(i)] = p;
        }
    }

    int predict(int ctx, int z_idx) {
        int x = clamp(z_idx + 4096, 0, 8192) * (bins - 1);
        int i = x >> 13;
        if (i >= bins - 1) i = bins - 2;
        int w = x - (i << 13);
        last_i = ctx * bins + i;
        int p0 = int(table[last_i] & 0xffffu);
        int p1 = int(table[last_i + 1] & 0xffffu);
        return (p0 * (8192 - w) + p1 * w + 4096) >> 13;
    }

    void update(int bit) {
        int tgt = bit ? 65535 : 0;
        for (int o = 0; o < 2; o++) {
            U v = table[last_i + o];
            int pv = int(v & 0xffffu);
            int cnt = int(v >> 16);
            int ncnt = cnt < 64 ? cnt + 1 : 64;
            int np = clamp(pv + (tgt - pv) / (ncnt + 4), 1, 65535);
            table[last_i + o] = U(np) | (U(ncnt) << 16);
        }
    }
};

static inline U oca_isqrt32(U n) {
    if (!n) return 1;
    W x = n, y = (x + 1u) >> 1;
    while (y < x) { x = y; y = (x + W(n) / x) >> 1; }
    return x ? U(x) : 1u;
}

template<bool decode, class Data, class Coder, class Cells, class Last>
void online_apm_model(Data& data, Coder& ac, Cells& cells, Last& last) {
    // Exact integer inverse of prob[4096 + z] for z in [-4096, 4096].
    vector<int> inv_prob(65537);
    int zcur = 0;
    for (int p = 0; p <= 65536; p++) {
        while (zcur < 8192 && prob[zcur + 1] <= p) ++zcur;
        inv_prob[p] = zcur - 4096;
    }

    memset(weights, 0, sizeof(weights));
    auto expert = make_unique<Experts>();
    ApmStage apm1(256, 65);
    ApmStage apm2(256 * 8, 33);
    ApmStage apm3(2048, 33);
    vector<U> fisher(size_t(640) * size_t(N), 0u);

    U word = 0, prev = 0, older = 0, classes = 0, fold = 0, col = 0, match = 0, len = 0;
    for (U i = pad; i < data.size(); i++) {
        const B* p = data.data() + i;
        U a = p[-1], b = p[-2], c = p[-3], d = p[-4], u = a | 32;
        bool letter = u >= 97 && u <= 122;
        if (letter) word = word * 263 + u;
        else if (word) { older = prev; prev = word; word = 0; }
        classes = classes * 8 + (letter ? 1 : a == 32 ? 2 : a >= 48 && a <= 57 ? 3 : a == 10 ? 4 : a < 32 ? 5 : a >= 128 ? 6 : 7);
        fold = fold * 32 + (u & 31);
        col = a == 10 ? 0 : col + 1;
        U h = a + 256 * b + 65536 * c + 16777216 * d;
        expert->start(p, i, h, word, prev, classes);
        U& slot = last[hash32(h) & (last.size() - 1)];
        if (len && data[match] == a) { ++match; len = min(255u, len + 1); }
        else {
            len = 0; match = slot;
            if (match) while (len < 128 && p[-1 - int(len)] == data[match - 1 - len]) ++len;
            if (len < 4) len = 0;
        }
        slot = i;
        U h6 = h * 65537 + p[-5] * 256 + p[-6], h8 = h6 * 65537 + p[-7] * 256 + p[-8];
        U keys[N] = {0, a, h & 65535, h & 16777215, h, h6, h8, h8 * 257 + p[-10],
            b, c, a + c * 256, a + d * 256, a + p[-5] * 256, p[-4] * 256u + p[-8],
            word, word * 197 + prev, word + older * 271, prev * 197 + older + a * 65537,
            classes & 4095, classes, a + 256 * (classes & 32767), fold, col % 128 * 256 + a};
        for (int j = 0; j < N - 1; j++) keys[j] = hash32(keys[j] + U(j) * 2654435769u);
        U pre = 1;
        for (int k = 0; k < 8; k++) {
            int x[N]; Cell* rows[N - 1]; int depth = 0;
            for (int j = 0; j < N - 1; j++) {
                U id = keys[j] + pre * 0x9e3779b9u;
                Cell& r = cells[id >> 7];
                rows[j] = &r;
                if (r.tag != uint16_t(id)) r = {uint16_t(id), {0, 0}};
                x[j] = logs[r.count[1]] - logs[r.count[0]];
                if (j < 8 && x[j]) depth = j;
            }
            bool active = len && ((256u + data[match]) >> (8 - k)) == pre;
            x[N - 1] = active ? ((data[match] >> (7 - k) & 1) ? 1 : -1) * (32 + logs[len]) : 0;
            int gi[4] = {k, int(8 + a), int(264 + pre), int(520 + depth + 8 * active + 16 * (classes & 3))};
            int sum = 0;
            for (int m : gi) for (int j = 0; j < N; j++) sum += weights[m].w[j] * x[j];
            int z = sum >> 12;
            int q = prob[4096 + clamp(z, -4096, 4096)];
            int alt = expert->forecast(z, q, x, pre, depth, k, active);
            int za = inv_prob[clamp(alt, 0, 65536)];
            int p1 = apm1.predict(int(pre), za);
            int p2 = apm2.predict((int(pre) << 3) | depth, za);
            int p3 = apm3.predict((k << 8) | int(a), za);
            int zmix = (3 * za + 2 * inv_prob[p1] + 2 * inv_prob[p2] + inv_prob[p3] + 4) >> 3;
            int out = clamp(prob[4096 + clamp(zmix, -4096, 4096)], 1, 65535);
            int bit = ac.template code<decode>(U(out) << 14, (data[i] >> (7 - k)) & 1);
            if (decode) data[i] |= B(bit << (7 - k));
            apm1.update(bit);
            apm2.update(bit);
            apm3.update(bit);
            int err = bit * 65536 - q;
            U fish = U((W(q) * W(65536 - q)) >> 18);
            if (fish < 128u) fish = 128u;
            for (int m : gi) {
                U* fh = fisher.data() + size_t(m) * size_t(N);
                for (int j = 0; j < N; j++) {
                    int xj = x[j];
                    if (!xj) continue;
                    U add = (fish * U(xj * xj)) >> 12;
                    U cur = fh[j] - (fh[j] >> 8);
                    cur = (add <= 2000000000u && cur <= 2000000000u - add) ? cur + add : 2000000000u;
                    fh[j] = cur;
                    int64_t denom = int64_t(oca_isqrt32(cur + 12000u)) * 30;
                    int step = int((int64_t(err) * int64_t(xj)) / denom);
                    weights[m].w[j] = clamp(weights[m].w[j] + step, -65536, 65536);
                }
            }
            expert->update(bit, alt, q);
            for (auto r : rows) r->update(bit);
            pre = 2 * pre + bit;
        }
    }
}

#endif
