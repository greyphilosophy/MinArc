// A rank-only experiment. Separate streams reset per tier. Little-endian host.
#include <bits/stdc++.h>
using namespace std;
using U = uint32_t;
using V = vector<unsigned char>;
int main() {
  vector<uint16_t> a(356941);
  ifstream f("ranks.bin", ios::binary);
  if (!f.read((char *)a.data(), a.size() * 2))
    return 1;
  if (f.peek() != EOF)
    return 2;
  for (auto [lo, hi, b] : vector<tuple<int, int, int>>{
           {0, 128, 7}, {128, 1152, 10}, {1152, 22264, 15}}) {
    vector<U> seq;
    for (U v : a)
      if (v >= U(lo) && v < U(hi))
        seq.push_back(v - lo);
    vector<V> streams(10);
    auto run = [&](int id, bool read) {
      const U p = 4, w = 512, d = 1, r = 851968, scale = 64;
      int lut[4097];
      for (int i = -2048; i <= 2048; i++)
        lut[i + 2048] = 2048 + 2040 * i / (abs(i) + int(scale));
      auto &out = streams[id];
      vector<int8_t> W(16 * w), M(r);
      int lim = (1 << (p - 1)) - 1;
      U L = 0, H = ~0u, X = 0, prev = 0, t = 0;
      size_t at = 0;
      if (read)
        for (int j = 0; j < 4; j++)
          X = X * 256 + out.at(at++);
      for (U actual : seq) {
        U prefix = 1;
        for (int j = b - 1; j >= 0; j--) {
          U h = prefix * 2654435761u;
          U keys[5] = {0, 1 + (prev & 7), 9 + ((h >> 24) & 15),
                       25 + ((h ^ (prev * 2246822519u)) % (w - 25)),
                       25 + ((h >> 8) % (w - 25))};
          auto z = &W[j * w];
          U k = r ? ((h ^ (prev * 3266489917u)) % r) : 0;
          int s = (r ? M[k] : 0);
          for (U u : keys)
            s += z[u];
          U prob = lut[s + 2048];
          int bits = 12 + id % 5, den = abs(s) + scale;
          int mag =
              ((2040 * abs(s) << (bits - 12)) + (id >= 5 ? den / 2 : 0)) / den;
          U q = (1 << (bits - 1)) + (s < 0 ? -mag : mag);
          U mid = L + ((uint64_t(H - L) * ((1u << bits) - q)) >> bits);
          U y = read ? (X > mid) : ((actual >> j) & 1);
          if (y)
            L = mid + 1;
          else
            H = mid;
          while ((L >> 24) == (H >> 24)) {
            if (read)
              X = X * 256 + out.at(at++);
            else
              out.push_back(L >> 24);
            L <<= 8;
            H = (H << 8) | 255;
          }
          if (t % d == 0 && (y ? prob < 3584 : prob > 512)) {
            int delta = y ? 1 : -1;
            for (U u : keys)
              z[u] = clamp(z[u] + delta, -lim, lim);
            if (r)
              M[k] = clamp(M[k] + delta, -lim, lim);
          }
          prefix = prefix * 2 + y;
        }
        prev = prefix - (1u << b);
        if (read && prev != actual)
          abort();
        t++;
      }
      if (!read)
        for (int j = 3; j >= 0; j--)
          out.push_back(L >> (8 * j));
      if (read && at != out.size())
        abort();
    };
    for (int i = 0; i < 10; i++) {
      run(i, false);
      run(i, true);
      auto &data = streams[i];
      ofstream out(to_string(lo) + "-" + to_string(i) + ".chunk", ios::binary);
      if (!out.write((char *)data.data(), data.size()))
        return 3;
      cout << lo << " " << i << " " << data.size() << endl;
    }
  }
}
