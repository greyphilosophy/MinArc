# Three moving averages per expert on full Calgary

Run from the repository root with Lean 4.19.0, GCC 14.2.0 and Linux x86-64.
The input is the raw alphabetically concatenated 14-file Calgary challenge
stream. Its length is 3,141,622 bytes and its SHA-256 is
`3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`.

```sh
python -m research.shortest_x86.capacity.regional /tmp/whole234 --jobs 8 --output /tmp/cal.run > /tmp/prices.json
python -m unittest research.shortest_x86.capacity.test_regional
```

Alternatively run the serial optimizer with
`python research/shortest_x86/standalone.py --regional /tmp/whole234 /tmp/cal.run`.
The output is a standalone static ELF that writes the concatenation to stdout.
No filenames or directory metadata are reconstructed. Keep executables local.

## Policy

Use the differentiated 32×27 book1 model, steering 15/16, early output
rate 64/64 until 32,768 ensemble decision misses, then 1/64. Preserve the
original compiled reader as the first plan. No file boundaries are provided.

For each completed byte each expert sums eight approximate surprise charges.
Use the binary32 representation of the probability it assigned to the observed
bit, clamped to at least 2^-16. Subtract the exponent and top nine mantissa
bits from 127 × 512. This approximates minus log base two by linear segments
and uses units of 1/512 bit. Changes affect only future bytes.

The fast and slow averages start at two bits and use rates 1/32 and 1/512.
A gap strictly above 1.85 bits feeds a one into a third moving average,
otherwise zero. That persistence average starts at zero and uses rate 1/64.
Every division rounds down. The grid crosses thresholds 0, 256 and 384
in 512ths with output boost numerators 4, 16 and 64 in 64ths. Zero
removes the persistence requirement but still requires a high gap.
From a cleared state the 50% and 75% thresholds take 48 and 101 consecutive
high samples respectively. Downward rounding caps persistence at 449/512.
Persistence measures recent elevated gaps, not the duration of future regimes.

After warmup and the global early phase, a qualifying expert alone resets
slow to fast, clears persistence, uses the temporary rate on the next
1,024 bytes and ignores alarms for 4,096 bytes including that burst.
Hidden learning rates and the voting rule stay fixed. Plan entries list
boost, persistence threshold, burst length and cooldown. All zeros means
the unmodified two-phase schedule.

## Accounting and proof boundary

The sizes array gives stripped static ELF bytes for -Oz, then -Oz with
-fno-tree-ter or -fno-inline. Each row charges arithmetic termination,
headers, alignment, compiled constants, state initialization, detection,
learning, decoding and output. Reader is the entire non-stream remainder.
The chosen schedule is compiled in, with no transmitted alarms or side data.
RAM is the writable segment reservation including output, excluding stack.
The five per-expert unsigned arrays use 640 logical bytes on the stack plus 128 for current-byte surprise.
Timings in seconds are wall times under concurrent load, excluding compilation
and proof checking. Search and proof are offline.

Plasticity.lean models the statistic updates, gating, isolation, bounds,
reset and next-byte behavior. The generated proof checks the measured grid,
complete prices and minimum. Floating-point forecasts, C++ equivalence and
the measured inputs to the certificate remain empirical. Selection cannot
cost more than the included fallback. No global optimality is implied.

## Full Calgary prices

| Boost /64 | Gate /512 | Expert alarms | Stream | Reader | ELF |
|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 0 | 972801 | 1944 | 974745 |
| 4 | 0 | 22642 | 969694 | 2376 | 972070 |
| 4 | 256 | 17062 | 967816 | 2456 | 970272 |
| 4 | 384 | 10102 | 967318 | 2456 | 969774 |
| 16 | 0 | 23116 | 1024538 | 2376 | 1026914 |
| 16 | 256 | 19281 | 1013076 | 2456 | 1015532 |
| 16 | 384 | 11356 | 988890 | 2456 | 991346 |
| 64 | 0 | 23248 | 1097971 | 2360 | 1100331 |
| 64 | 256 | 20687 | 1110197 | 2440 | 1112637 |
| 64 | 384 | 13629 | 1041252 | 2440 | 1043692 |

The 4/64 boost with a 384/512 gate saved 5,483 stream bytes for 512
additional reader bytes, net 4,971 bytes. Relative to the best two-average
control it saved 2,376 stream bytes for 80 additional reader bytes, net
2,296 bytes. The best build used -Oz -fno-tree-ter. Its writable segment
reserves 121,470,326 bytes including output. Across the 32 experts, alarm
counts ranged from 305 to 329. All schedules left the global early phase
after 42,407 bytes. These local alarms are neither distinct file boundaries
nor additional transmitted data.

This result compares the research 32×27 family on the continuous stream.
It is larger than the specialized full Calgary compressor. It does not
replace the default or establish improvements on each individual file.

All ten cheapest-per-schedule ELFs reproduced the entire input exactly
from an empty directory with an empty environment and stdin from /dev/null.
The ledger records the SHA-256 and replay seconds for each. The 30 prices
include 20 alternate builds that were sized only.
