# GLn contexts in the raw-byte adaptive mixer

The smallest tested standalone build is **655,992 bytes** on full Calgary.
The nibble context saved 666 bytes in the stream and cost 29 bytes in
the reader. This is a net saving of 637 bytes (0.097%) compared with
the byte-identical 656,629-byte compact OCM1 control. The existing
[compact switching build](../../proofs/COMPACT_SWITCH.md) remains
23,656 bytes smaller on its recorded measurement. This search concerns
OCM1 only. Calgary was used for development.

## Run

Use Linux x86-64 with Lean 4.19.0, Python 3, GCC/G++, GNU ld and zlib.
Follow the [manifest instructions](README.md) to prepare solid.
Choose a new path for the output executable.

```sh
python3 minarc.py gln solid contexts.run --mixer --jobs 3 > costs.json
./contexts.run > recovered
cmp solid recovered
python3 research/gln/price_mixer.py costs.json
python3 research/gln/check_mixer.py
```

The default is one trial at a time. The seven initial builds ran with
three workers. After inspecting the single-context results, we tested
one more pairing in a separate overlapping job that reused the generated
tables. The CLI includes that pairing in its eight builds. Each candidate
must reproduce the input before selection. Ties retain the earliest entry.
Ordinary OCM1 and the earlier GLn preprocessing search remain available.

## Context definitions

The raw byte stream, original 23 hashed contexts, match prediction and
four adaptive weight groups stay in place. Before a new byte, let a and
b be the previous and second previous bytes, with zero padding on the left.
Each active context shifts a digit into a zero-initialized key, including
the initial update with (b,a) = (0,0). Arithmetic wraps modulo 256.

| Mask | Digit from recovered bytes | Window |
|---:|---|---:|
| 1 | Low nibble after exchanging the nibbles of a, i.e. its original high nibble | 6 × 4 bits |
| 2 | Swap the nibbles of the difference between swapped a and swapped b | 2 × 8 bits |
| 4 | Low nibble of a minus the divisor count of b+1, after subtraction | 4 × 4 bits |
| 8 | High nibble of a minus the Eisenstein coefficient at b+1, after subtraction | 4 × 4 bits |
| 16 | Top three bits of the Frobenius exponent 3a modulo 256 | 6 × 3 bits |

The new keys are hashed with the context index and partial bit prefix.
A separate 2^22-entry count table prevents eviction of original contexts.
Each log-count difference receives its own learned weight in each group.
All weights start at zero and update with the existing prediction error.
Some contexts preserve only a few bits of a transformed symbol because
the decoder predicts and recovers the full raw byte directly.

## Measured sizes and CPU

One 3,141,622-byte stream in [manifest](../calgary.sha256) order. SHA-256
`3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`.
The [raw record](mixer-calgary.json) includes all image hashes, recovered
hashes, stage times and process high-water marks.

| Inputs added | Payload B | Other B | ELF B | Δ B | Encode CPU s | Decode CPU s |
|---|---:|---:|---:|---:|---:|---:|
| None | 654,257 | 2,372 | 656,629 | 0 | 16.704 | 56.905 |
| Nibble | 653,591 | 2,401 | 655,992 | −637 | 35.640 | 50.803 |
| Transport | 654,260 | 2,415 | 656,675 | +46 | 30.284 | 47.697 |
| Divisor count | 653,910 | 2,720 | 656,630 | +1 | 38.272 | 43.851 |
| Eisenstein | 653,963 | 2,720 | 656,683 | +54 | 33.108 | 43.014 |
| Frobenius | 653,885 | 2,404 | 656,289 | −340 | 36.712 | 31.003 |
| All five | 653,890 | 3,232 | 657,122 | +493 | 23.608 | 30.373 |
| Nibble + Frobenius | 653,602 | 2,441 | 656,043 | −586 | 37.961 | 27.432 |

The reader price includes ELF and program headers (232 bytes), code,
constants including any coefficient tables, padding and alignment.
The arithmetic payload includes termination, lookahead and padding.
The temporary 12-byte frame is removed. Length and context choice are
compiled in. No external selector, model, proof, program or table is
needed. Output is the original stream, without directory metadata,
names, boundaries or a CRC. Use trusted files only.

Each extended build reserves 16 MiB extra zero-filled counter storage
and 2,560 bytes per added weight column. These affect memory, not file length.
The largest recorded single-process high-water mark was 217,860 KiB.
The winning ELF separately used 159,232 KiB peak RSS.

GCC/G++ 14.2, Xeon Platinum 8573C, single-threaded codecs on a shared host.
Times are user plus system CPU. Concurrent jobs and load make per-row
speed comparisons noisy. The initial search took 560.000 CPU seconds
and 228.199 wall seconds. The extra pair took 69.538 CPU seconds and
69.592 wall seconds. Their wall intervals overlap.

| Search stage | CPU s |
|---|---:|
| Staging, Lean and table generation | 8.612 |
| Encoder compilation | 33.709 |
| Arithmetic encoding and payload staging | 252.289 |
| Reader assembly and linking | 3.545 |
| Extraction including pipes | 331.078 |
| Remaining dispatch, hashes, comparisons and I/O | 0.304 |
| Total across eight trials | 629.538 |

The sum excludes the discarded disk-full attempt, development and separate
validation. An independent replay with an empty environment verified
all 14 original files, hashes and EOF in 35.297 CPU seconds. Rechecking
the eight recorded prices in Lean took 1.529 CPU seconds.

In an additional sequential replay the byte-identical baseline took
24.362 CPU seconds and the nibble executable took 27.487 CPU seconds
(12.8% more). Both recovered the full input. This is a single pair
under shared load, without a speed guarantee.

## Verification scope

The Lean model extends MinArc.Adaptive with configurable history keys.
It proves key bounds, prefix causality, clipped updates, and adaptive
rank round trips for arbitrary masks and input lists. The synchronization
theorem uses MinArc's abstract rank coder. The native executable uses
arithmetic coding. All eight native builds were tested by executing and
comparing every output byte. The finite minimum proof assumes the supplied
costs and covers the tested schedule, not every possible context subset.

Lean and C++ agreed on all 131,072 rolling updates per enabled feature
on a stream containing all 65,536 ordered byte pairs. They also agreed
on 7,904 bit probabilities per build (63,232 comparisons) on MinArc's
988-byte mixed fixture. The unmodified mask matched the pinned original
probability digest. Each temporary frame decoded exactly. This separate
trace audit used 273.690 CPU seconds with the Lean modules already built.
