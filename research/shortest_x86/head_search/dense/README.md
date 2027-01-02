# Dense gated recurrence on Calgary

Width 64 with progressive updates gave the smallest stream. Width 128 with
progressive updates added the most information to the twelve cached forecasts
under hindsight selection. Those rankings answer different questions.

| Width | Schedule | Raw bytes | Long20 bytes | Hindsight gain in bytes | Expanded replay |
| ---: | --- | ---: | ---: | ---: | ---: |
| 32 | fixed | 493057 | 492966 | 3731.7 | 462281 |
| 32 | progressive | 493004 | 492916 | 3922.4 | 462090 |
| 64 | fixed | 492822 | 492736 | 3759.1 | 462253 |
| 64 | progressive | 492754 | 492666 | 4266.9 | 461745 |
| 128 | fixed | 492911 | 492828 | 3954.1 | 462058 |
| 128 | progressive | 492787 | 492705 | 4541.7 | 461471 |
| 256 | fixed | 493284 | 493198 | 3873.9 | 462138 |
| 256 | progressive | 493531 | 493442 | 4409.5 | 461603 |

Each row is one ARM64 glibc run with the same rates and initialization rule.
Width also changes word vectors, retrieval coordinates and readout. The fixed
schedule uses disjoint 12-byte windows. The progressive schedule starts with
12 frames, advances by 4 and clears direct output errors on retained frames.
Stride grows by one per 2500 credited bytes up to 20. Window length is the
larger of 12 and twice the stride. We used the text schedule throughout,
without auxiliary tasks or a binary reset. See [model scope](../CHAMPION_GATES.md).

All raw and filtered streams passed arithmetic replay. Of 18,022,496 events,
8,064 are implied. In replay.json gain sums positive improvements over the
best old forecast per coded event in Q24 bits. Divide by 134217728 for bytes.
Harm sums losses. Shared and severe restrict gain to old true-symbol scores
below 16384 and 2048 respectively. Rescued counts crossings of 16384.

The combined row takes the best of eight new predictions after seeing the
outcome. Its expanded replay also allows all twelve old forecasts and drops
from 466012 to 454144 bytes, with a 454143-byte floor. This selection cannot
be decoded without additional information. Ladder.lean checks the arithmetic
and excludes totals below 511909 and 507906 for these raw menus under the
pinned charge, measured gains, coding envelope and fixed overhead. It does
not validate the measurements or constrain learned mixtures outside the menu.

## Reader pricing

All eight glibc forecasts diverged from x86-64 musl within 65536 events.
Using musl 1.2.5 on both sides matched all eight prefixes. For width 64
progressive, ARM64 and QEMU x86-64 also matched all 72089984 forecast bytes.
That run measured 492747 raw and 492660 Long20 bytes. The best cross-built
prefix gives a projected 492660 + 61369 + 16597 = **570626** bytes.
Beating the verified 569079 from #251 requires a reader of at most 15049
bytes at that stream length, a saving of 1548 bytes.
The [r96 result from #246](../../optimality/width.md) tightens the target
to 569061 total bytes. A strict win needs at most 15031 packed bytes,
a saving of 1566 bytes with the same stream.

prices.json records compile and train seconds, source hashes, prefix tests
and four layouts per stream. The historical single_keep control reproduces
all four compact mask 1 costs. Only the reader and first 4800 GEO bytes
enter prefix compression. Placeholders preserve remaining lengths. The PR 99
seed and native x86-64 host were unavailable. No standalone recovery or
minimum reader size is claimed.

## Reproduction

Run from the repository root with private absolute paths and fresh output
directories. Use one emit command per Spark, then collect both directories
privately for replay with the [original cache](../DIAGNOSTICS.md).

```bash
set -eu
umask 077
mod=research.shortest_x86.head_search.dense
ionice -c3 nice -n19 python3 -m "$mod.ladder" emit "$A" "$SIGNALS" w32_progressive w64_fixed w128_progressive w256_fixed
ionice -c3 nice -n19 python3 -m "$mod.ladder" emit "$B" "$SIGNALS" w32_fixed w64_progressive w128_fixed w256_progressive
python3 -m "$mod.ladder" replay "$OUT" "$CACHE" "$A" "$B"
python3 -m "$mod.price" "$PRICE" "$GEO_STREAM" "$MUSL_LIB/libc.a" w64_progressive 492660
```

Generate GEO_STREAM with tier_sharing.direct.bank.stream on Calgary geo,
parameters (0,0,0) and the width-64 descent winner and pool header used in
price.py. The script checks the stream digest. Pricing used Debian cross
G++ 14.2 and binutils 2.44. For the x86-64 probe use the generated headers
in PRICE and the same static musl directory. For ARM64, copy the generated
PRICE headers and restore norm=__builtin_sqrtf(norm) in place of the sqrtss
assembly. Keep the traps. Compile probe.cpp with native G++ using
`-ffp-contract=off -O3 -std=c++17 -fno-exceptions -fno-rtti -nostdlib -static -fno-pie -no-pie -fno-stack-protector`
and link with native ld and ARM64 musl in the same order. Compare the two
forecast files with cmp.

```bash
d=research/shortest_x86/head_search/dense
x86_64-linux-gnu-g++-14 -I"$PRICE" -std=gnu++17 -Oz -fno-inline-functions-called-once \
  -fno-schedule-insns2 -fpermissive -fno-strict-aliasing -fno-threadsafe-statics \
  -fwrapv -nostdlib -ffreestanding -static -fno-stack-protector -fno-asynchronous-unwind-tables \
  -fno-exceptions -fno-rtti -fno-pie -no-pie -c "$d/probe.cpp" -o "$PRICE/probe.o"
x86_64-linux-gnu-ld -static "$MUSL_LIB/crt1.o" "$MUSL_LIB/crti.o" "$PRICE/probe.o" \
  "$MUSL_LIB/libc.a" "$MUSL_LIB/crtn.o" -o "$PRICE/check"
qemu-x86_64 "$PRICE/check" < "$SIGNALS" > "$PRICE/forecast"
sha256sum "$PRICE/forecast"
```

Public checks use Lean 4.19.0 and require no forecasts.

```bash
set -eu
python3 -m unittest research.shortest_x86.head_search.dense.test_ladder
cd research/shortest_x86/head_search
export LEAN_PATH="$(mktemp -d)"
for m in Twelve ChampionGates; do
  lean -DwarningAsError=true -o "$LEAN_PATH/$m.olean" "$m.lean"
done
lean -DwarningAsError=true ChampionGatesTests.lean
lean -DwarningAsError=true dense/Ladder.lean
```
