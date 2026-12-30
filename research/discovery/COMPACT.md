# Compact OCSW schedule and reader optimization

Run from the repository root with Linux x86-64, GCC/G++ 14.2, GNU ld
2.44, OpenMP, zlib headers, Python 3.12 and Lean 4.19.0 on PATH. The
experiment is opt-in. It processes a file or all 14 manifest entries in
a Calgary directory. Choose a fresh output name. Use trusted images only.

```sh
python3 minarc.py discover /path/to/calgary new.run --compact-opt > run.json
./new.run > recovered.bin
python3 -m unittest research.discovery.test_compact
cd research/discovery
lean -DwarningAsError=true -o Compact.olean Compact.lean
LEAN_PATH=. lean -DwarningAsError=true CompactCalgary.lean
```

The CLI runs serial extraction and uses two OpenMP threads during fitting.
Its trace uses 136 temporary bytes per source byte (427,260,592 bytes here).
Budget additional temporary disk for the objects, cost tables, streams and
images. Regenerate cost tables with the CLI. Their digests are recorded in
[compact.json](compact.json). The separate Lean commands check the theory
and the published price ledger without needing Calgary.

## Search and proof boundary

The reference image is the previous 632,306-byte tuned joint reader.
Refitting reproduced its original packet and the linked control hash.
All models use masks 21, 11, 19, prior 32 and a 16,384-visit halving limit.

* Modes 0 and 1 train on forecast zero and maintain a local error history.
  Modes 2 and 3 instead reuse the existing second adaptive correction
  learner's error shift register. Only its low five bits affect parity.
* Odd modes share a bank between both prediction sides. This halves the
  number of bins from 2,048 to 1,024. All forecasts reuse the same update.
* In modes 0–3 the counter update uses the reference forecast and decoded
  bit regardless of which probability codes the bit. This permits exact
  dynamic programming over selector sequences. Refit the sequence for
  each of five widths (64, 256, 1024, 4096 and 16384 bytes) for each mode.
* Mode 4 takes the previous schedule as given and trains from its selected
  forecast. Its future state would change if that schedule changed. It is
  only compared for that fixed schedule.
* Each of the 21 streams is linked to five key implementations under two
  compiler profiles. Keys 0–4 are direct parity, factored XOR, a constexpr
  table, x86-64 TEST/SETPO and indexed MOVZBL. The factored form shares
  the XORs of bit zero with bits one and four. The two profiles use the
  compact reader's size flags, then additionally disable branch probability
  guessing. Together with the original control, this is 211 linked images.
  The assembly search is bounded to these kernels and profiles.

[Compact.lean](Compact.lean) proves parity identities, history truncation,
shared index bounds, independence of reference-trained updates, the
Bellman lower bound and its attainability, and monotonic byte rounding.
For each of 261,548 intervals the native encoder exports four measured
arithmetic costs including the two closing bits. Lean independently
folds those rows backwards and checks the optimum via the CLI against
the decoded path cost. The first selector costs two bits. Each subsequent
choice costs one bit to stay or three to change. Reader size is treated
as fixed for a given linked implementation and packet layout.

[CompactCalgary.lean](CompactCalgary.lean) proves the minimum of the
recorded 211 prices. The proof takes the measured costs as inputs. It
does not certify the C++ compiler, assembly semantics, cost measurement,
alternate fitted models, or arbitrary executables. The native replay checks
all 21 streams against the recorded causal forecasts, including selectors,
per-interval costs, source bytes, lookahead and final padding. The two
assembly kernels were checked against the parity formula. Only the first
minimum image was executed independently without forecasts in this run.

## Calgary results

| History and bank | Best stream bytes | Reader bytes | ELF including 107 configuration bytes |
|---|---:|---:|---:|
| Previous control | 622531 | 9668 | 632306 |
| Reference, separate | 622594 | 9588 | 632289 |
| Reference, pooled | 622596 | 9572 | 632275 |
| Reused, separate | 622643 | 9572 | 632322 |
| Reused, pooled | 622649 | 9572 | 632328 |
| Previous schedule, specialized | 622531 | 9588 | **632226** |

The best build of each reference-trained family used width 16384.
Three builds tied at 632,226 bytes. The chosen one uses TEST/SETPO with
the default size profile. Specializing the old reader with direct parity
saved 64 bytes, and selecting the assembly kernel saved another 16.
The arithmetic stream matched the previous winner byte for byte.

The final stream contains 4,979,565 renormalization bits, 261 selector
bits, 384 interval closing bits, 32 guard bits and six padding bits. The
configuration includes ten fitted bytes, 96 guidance bytes and one grid
ID. Headers, static support, alignment and all constants are in the ELF.
The output is the 3,141,622-byte concatenation. The file names and
boundaries are external to this comparison. The optional MFD1 table would
add 143 bytes before directory extraction code. The standalone output
matched the input assembled from the SHA-256 manifest, including EOF.
Winner SHA-256 is
`6b4bd3e46b6ba54e1ec287c8bce08a298fb649b3101303ed09be1b07cebf170b`.

## CPU ledger

| Successful Calgary stage | CPU seconds |
|---|---:|
| Input checks and fit compiler | 6.030 |
| Fit and forecast trace | 129.828 |
| Search compiler | 11.041 |
| Control recoding and 20 optimized schedules | 28.524 |
| Packet generation, reader compilation and links | 44.865 |
| Replay compiler | 10.001 |
| All 21 stream replays | 31.827 |
| Lean certification and ledger comparisons | 13.713 |
| Standalone winner recovery and comparison | 148.559 |
| **Total** | **424.389** |

User plus system CPU, including child processes. The ledger sums the
successful stages on a shared host. Some stages overlapped, so this is
not elapsed time. Peak reported child RSS was 704,896 KiB. The final
standalone replay ran in / with an empty environment. Timings are from
one run and do not support a speedup claim. Separate checks of the saved
Lean files used 4.164 CPU seconds and eight regression tests used 4.445.
A separate small end-to-end CLI run used 84.214 CPU seconds including
startup and JSON output. Development and smoke tests are outside the
Calgary ledger.
