# Set relationships and partition certificates

General's opt-in `--sets` compares the incumbent with two kinds of
independently decodable records. It searches the original bytes, and when
available it also searches the guidance bytes of OCSW, OC5A or OCM4.
A prior Y wrapper for guidance is expanded first. The original native
header, checksum and arithmetic payload remain intact. A strict win after
the optional frontier enables MNS1. The default compressor is unchanged.

## What is optimized

Split each byte into four two-bit digits, low pair first. Consider the
15 nonempty subsets A of the four-symbol alphabet. For an n-digit segment,
let m be the size of A. The rank of a word is its zero-based position in
lexicographic order among eligible words. Each rank occupies the smallest
whole number of bytes sufficient for the entire nonempty set.

| Family | Cardinality | Record overhead before rank |
|---|---|---:|
| All words over A | mⁿ | 2 |
| Words over A containing its largest symbol | mⁿ − (m−1)ⁿ | 2 |
| Words over A with exactly r copies of symbol i in A | C(n,r) (m−1)ⁿ⁻ʳ | 3 |
| Fixed counts of all four symbols | Multinomial coefficient | 5 |

All overhead is in bytes. Each record begins with its byte length and a
descriptor. Values 1–15 give the mask, 17–31 add 16 to the mask for set
difference, 32 + 4 × mask + i introduces a count byte, and 96 introduces
three count bytes with the last count inferred. Counts that would overflow
a byte are ineligible for that descriptor. A singleton takes zero rank
bytes. A rank outside the declared set fails decoding.

The S tag and one mode byte cost two bytes per member. Mode 0 reconstructs
the raw chunk. Mode 1 reconstructs ceil(chunk length / 32768) guidance
bytes and puts them back after the 25-byte native header. A record spans
1–64 bytes. The encoder allows internal boundaries every 32 raw bytes
or every four guidance bytes, and always includes the final endpoint.
The decoder needs only record lengths. The optimizer's proof data costs
encoder time and memory and is never needed for recovery.

## Five relationships

[SetCertificates.lean](SetCertificates.lean) defines the general rules,
and [sets.py](../optimization/sets.py) applies them to words.

1. Inclusion. When a word contains digit i, every subalphabet of the
   alphabet omitting i fails membership.
2. Exclusion. An alphabet disjoint from the observed symbols and every
   subalphabet of it are impossible for a nonempty segment.
3. Intersection. Combine an alphabet restriction with a symbol-count
   constraint. A full histogram intersects several such constraints.
4. Difference. Remove words using only the alphabet without its largest
   symbol. The encoder and decoder count only valid suffixes while the
   required symbol remains unseen.
5. Dominance. With the same fee, the support of the observed word has
   at most the rank width of any larger alphabet. The argument extends
   to a fixed count for a present digit. An absent anchor with count zero
   cannot beat the plain support, which has a smaller fee. Difference
   models are checked separately.

## What the certificate proves

For each allowed segment i to j, let c(i,j) be its cheapest eligible
record. A proposed table d starts at zero. The independent price check
enumerates all compatible masks and anchors, including absent anchors.
It checks every inequality

    d[j] ≤ d[i] + c(i,j).

Summing along any path gives a lower bound on its cost. A feasible path
matching the final bound proves a minimum. The Python checker validates
the chosen descriptions, membership, physical prices and complete path.
A separate round trip checks each winning packet before selection.

Lean proves the local exclusion and dominance certificate, and proves
that the executable path checker implies both feasibility and minimality
for its edge menu. [SetCertificatesTests.lean](SetCertificatesTests.lean)
recomputes the 264 segment minima directly from the measured Calgary
guidance using all masks and the cardinality formulas. The concrete
evaluation uses Lean's native_decide. The general path theorem uses
no native evaluation. Tests also reject an overpriced path and a missing
witness. The proof covers this finite partition model. It does not verify
the entire Python or C++ implementation or establish unrestricted
compression optimality.

## Reproduction

Run from a General checkout with commit 5f39b9c available in Git history,
Lean 4.19.0, Python 3.11+, g++, OpenMP and zlib. Supply the 14 lowercase
files matching research/calgary.sha256.

```sh
bash core/build.sh
bash proofs/check-v1.sh
python3 selftest.py
python3 -m optimization.bench_sets /path/to/calgary
```

The [benchmark](../optimization/bench_sets.py) uses a single sorted stream
with one worker, bank, splice, reconstruction, depth-two frontier and
targets. The trial adds only `--sets`. Both include a 143-byte MFD1
directory with names, lengths and CRC, a 48-byte stream header and a
40-byte frame. The [source package audit](../optimization/set_package.py)
stores the archive verbatim inside a ZIP and uses DEFLATE level 9 for
General sources, build files, license and a restore script. It includes
the full codec modules used for this comparison, including encoder code.
This is one reproducible distribution cost, not a minimum decoder size.
Both assume a preinstalled OS, Python, compiler and system libraries.
Tests, Lean tooling and encoder certificates are excluded from transmission.

## Full Calgary result

The [measurement](../evidence/sets.json) covers all 3,141,622 original
bytes in 14 files. Both commands recovered each file byte for byte.

| Run | Stream | Archive with directory | ZIP with source | Encode CPU s | Decode CPU s |
|---|---:|---:|---:|---:|---:|
| Targets | 623,155 | 623,298 | 697,518 | 244.48 | 109.56 |
| Targets and sets | 623,148 | 623,291 | 700,870 | 252.30 | 115.90 |

With the codec installed the saving is seven bytes. Including the source
package costs 3,352 extra bytes overall. The measured CPU times include
the CLI search, certificate checks during compression and ordinary CLI
recovery. Directory processing, builds and independent replay audits are
separate. The runs overlapped with other local work. Single-run time
differences are not stable estimates of the algorithm's marginal cost.

The previous guidance packet cost 79 bytes. Here are the winning records
for the same 96 original guidance bytes.

| Byte interval | Rule | Metadata | Rank | Total |
|---|---|---:|---:|---:|
| [0,60) | 188 zero digits among 240 | 3 | 33 | 36 |
| [60,68) | Only 2 and 3, with exactly one 2 | 3 | 1 | 4 |
| [68,96) | All four digits allowed | 2 | 28 | 30 |

The 70 record bytes plus two member bytes cost 72. Both versions recover
the same 623,084-byte OCSW member. The arithmetic payload did not change.
The other candidate, the raw set partition, also passed a separate full
replay but lost at 2,763,332 member bytes before framing. Its 196,351
edge checks plus the guidance graph's 264 account for 196,615 in total.

Both source ZIPs were extracted into clean directories. Rebuilding each
one and running its bundled restore script recovered all 14 files exactly.

These source sizes describe the original study. After integration the current
package takes its core file list from the current checkout so that it also
includes the OCM1 reader. The historical control still uses its pinned tree.
