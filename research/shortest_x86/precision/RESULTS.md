# Calgary results for minimum-precision averages

The smallest of 35 self-contained ELF files is **571,610 bytes**, an
eight-byte reduction from the 571,618-byte combined checkpoint. It uses
the earlier 15-bit endpoint context for the outer reader. None of the
new internal precision or boundary models reduced total executable size.

| Component | Control | Winner |
|---|---:|---:|
| ELF headers, outer code and constants | 994 | 994 |
| Serialized masks | 104 | 106 |
| Compressed inner reader and seismic headers | 13,138 | 13,128 |
| Seismic payload | 37,781 | 37,781 |
| Main and objects, shared arithmetic packet | 496,757 | 496,757 |
| Line breaks | 4,573 | 4,573 |
| Picture bytes on disk | 18,271 | 18,271 |
| **Complete executable** | **571,618** | **571,610** |

The last four picture bytes are zeros provided by the existing ELF
mapping. Each row includes its own code, learned constants, context
selection, arithmetic rounding, termination and alignment. No separate
selector, dictionary, weights file or runtime cache is required. The
output is the 14 files concatenated in manifest order, without filenames.
The winner SHA-256 is
`d730bf399b08cf97e5e3f866e3d736bfb21d91b86423e69332dbbd9eafd217a3`.

## Complete sizes with the 15-bit outer mask

| Inner model | Main only | Object only | Side only | Together |
|---|---:|---:|---:|---:|
| Minimum grid, 4 bits | 571,793 | 571,768 | 571,691 | 571,894 |
| Minimum grid, 8 bits | 571,989 | 571,770 | 571,663 | 572,051 |
| Minimum grid, 16 bits | 571,893 | 571,757 | 571,668 | 571,947 |
| Run boundaries | 571,668 | 571,667 | 571,663 | 571,680 |

The full menu contains the original control, the unchanged inner model
with each of two outer masks, and each of these 16 variants with both
outer masks. Exact prices and CPU measurements are in evidence/prices.json
and evidence/boundary.json. Main and object labels are separate in the
trace. Their arithmetic state is shared, so splitting the 496,757
physical bytes by domain would introduce artificial rounding. Their
control ideal lengths are 446,502.49 and 50,254.18 bytes. The object
model skips arithmetic coding on 8,064 bits implied by previous records
but updates its history with those bits.

The strongest side packet used an 8-bit grid. The extra context applied
to 543 of 248,986 decisions. It reduced the side packet from 4,573 to
4,571 bytes but added 55 compressed reader bytes. The net cost was 53
bytes. Inverting the teacher probability when coding changes instead of
absolute bits preserved all three packet lengths on this corpus. The
added reader instructions cost 70 bytes for the joint boundary version.

## Interval counts

| Domain | Binary decisions | Runs | Minimum intervals | Whole-window denominator |
|---|---:|---:|---:|---:|
| Main | 15,875,936 | 7,636,125 | 3,818,063 | 1,864 |
| Objects | 2,146,560 | 796,488 | 398,245 | 3,981 |
| Line breaks | 248,986 | 39,113 | 19,557 | 446 |

These are measurement counts for the three fixed decision sequences,
with no other hints. The final column is the minimum precision required
only to exclude one additional one after all marked spans have been
certified. It would not in general determine the whole count by itself.
The [proof boundaries and reproduction instructions](README.md)
distinguish these bounds from executable optimality.

## Verification and accounting

The control ran through the native decoder with empty environment, no
standard input and an isolated output comparison. It produced exactly
3,141,622 bytes with SHA-256
`3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`.
All source files were checked against research/calgary.sha256. Every
rebuilt outer program executed up to its actual inner exec. The selected
program and control passed identical inner bytes to Linux, hash
`7e2ccbf455df3bd763fd88d780fa95091a2518595105903b87614cc1327f57ff`.
One native replay through the control covered that common program.
The winner was stopped at handoff, so there is no separate native
timing for it. The native child used 1,551.958 CPU seconds in 1,689.620
wall seconds and peaked at 757,656 KiB.

All 17 distinct inner programs were rebuilt to the recorded hashes.
In a second build for each, the expensive teacher was replaced by the
pinned forecast trace. All 18,022,496 teacher labels and file IDs were
checked during each replay, side consumption was checked, and all 17
outputs matched the corpus byte for byte. These tests accompany the
native replay. Instrumented images do not enter the size comparison.

| Stage | CPU seconds | Wall seconds | Peak process KiB |
|---|---:|---:|---:|
| Grid search, builds and handoffs | 205.845 | 254.685 | 114,084 |
| Endpoint search, builds and handoffs | 87.535 | 131.394 | 112,428 |
| Independent rebuilds and cached replays | 1,311.114 | 1,427.002 | 401,948 |
| Native replay and comparison | 1,552.029 | 1,689.692 | 757,656 |
| Ledger audit and certificate generation | 0.099 | 0.104 | 20,964 |
| **Total** | **3,156.621** | Overlapping jobs | **757,656** |

CPU includes user and system time for parents and child processes,
including losing builds, both mask layouts, encoding, readback, linking
and checks. Each job was single-threaded on a shared Linux x86-64
Xeon Platinum 8573C host. Jobs ran concurrently. The process high-water
mark is not a simultaneous memory total. All data was one solid corpus.
The final Lean runs cost another 32.852 CPU seconds, the 15 passing
tests 35.802 and packaging the two cached traces 17.758. These stages
bring measured work to 3,243.033 CPU seconds. Historical production of
the checkpoint and traces, exploratory development and failed proof
attempts, interpreter startup outside the timers, writing reports and
transfers are excluded. No cold compression time or held-out result
is implied. See [the ledger](evidence/ledger.json) and
[Lean certificate](evidence/Minimum.lean).
