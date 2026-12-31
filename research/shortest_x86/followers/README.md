# Neural retrieval and word prediction on Calgary

The opt-in `followers` optimizer varies only the main arithmetic model of
the [overlapping suffix decoder](../suffix/README.md). All ten plans see
the same transformed byte stream. The original teacher, GEO, PIC, break
stream, coder, skip rules and seed stay fixed. Each run forecasts all
18,022,496 decisions, including 8,064 inferred bits that train the model
without spending arithmetic bits. These are in-sample results.

## What transferred from Epstein

We studied [Words and Recall in codec.hpp](https://github.com/Eppie/calgary-corpus-challenge/blob/640505db0003a1e0ba8d91b3be26e9c48e63cb91/codec.hpp#L527-L755).
The reference folds four recurrent networks into 128 signed coordinates
and searches up to 32,768 positions following the same byte. Its word
network scores a growing vocabulary using network state, embeddings of
two preceding words and their pair, and a learned log-age bias. Lexical
ordering narrows the active set. Training uses batches of eight and Adam.
We wrote smaller adaptations for a freestanding executable. There is no
claim of identical probabilities or a reproduction of Epstein's archive.

* **Shared state** learns three hashed embedding banks from one, two and
  four preceding bytes. A small deterministic byte vector breaks symmetry.
  A recurrent sum with 0.75 carry and softsign drives 255 binary outputs.
  Each bit trains its readout. At byte completion we apply the accumulated
  local gradient to the input rows. There is no backpropagation through
  earlier bytes. The exponential approximation interpolates powers of two.
* **Retrieval** quantizes the normalized 32-coordinate state and searches
  a ring per preceding byte. The score is a dot product minus 80 times
  the bit length of the age. Weight halves per 256 or 232 points below
  the best. The successor histogram starts with 0.1 times PPM mass.
  A query enters memory with its successor only after byte completion.
* **Words** uses ASCII letters and high bytes on text lanes, including
  dictionary codes in the transformed input. A FIFO vocabulary holds
  complete spellings up to 24 bytes. The previous two word hashes and
  their pair index learned context vectors. A 32-unit softsign layer
  scores every live word plus an unknown class at word start. We scan
  for compatible spellings and move end mass onto PPM delimiters.
  Separators trigger online gradient updates before insertion or eviction.
  Overlong words train the unknown class. The conditional plan preserves
  PPM letter mass at the first byte and conditions novelty on that branch.
* Each new signal is a residual relative to PPM in the existing mixer.
  Both sides learn from the same recovered history. Tables occupy RAM,
  with no serialized weights, exemplars, vocabulary or per-word indices.
  The executable pays for initializing and updating them through its code.

## Reproduction

Use the PR 99 seed, manifest-checked originals and pinned 576,719,872-byte
teacher signals described in the [suffix experiment](../suffix/README.md).
Use a different empty destination path that does not yet exist for each
command. Only the resulting executable is needed to decode. The run used
x86-64 Debian GCC 14.2.0, the existing freestanding -Oz link and the -O3
trace probe with floating point contraction disabled. Exact hashes may
depend on toolchain. No champion code or Calgary payload is distributed.

```sh
cli=research/shortest_x86/frontier_cli.py
python3 "$cli" followers audit
python3 "$cli" followers bench SEARCH SEED CALGARY SIGNALS
python3 "$cli" followers build BUILD SEED CALGARY SIGNALS
python3 "$cli" followers native NATIVE SEED CALGARY SIGNALS
python3 "$cli" followers joint JOINT SEED CALGARY SIGNALS
python3 -m unittest research.shortest_x86.followers.test_followers
```

Bench repeats the 524,288-bit prefix screen and every full build. Build
regenerates both layouts for the winner. Native also executes it. Joint
specifically rebuilds and executes the 512-word hybrid. The audit checks
the generated header hashes, trace and layout pairing, byte arithmetic,
prior control, native receipts and the exact Lean cost list.

[Followers.lean](Followers.lean) proves history and age bounds, score
ordering under quantization, table bounds, prefix pruning and exact
mass identities before floating point smoothing. It models individual
updates. [Prices.lean](Prices.lean) proves attainment and a lower bound
over the recorded pairs. Neither theorem verifies compiled machine code,
the measurements themselves, floating point equivalence or optimality
outside these measured candidates.

## Full Calgary results

The [screen](screen.json) ranked the small hybrid first by prefix loss.
All screened candidates proceeded to both layouts. Additional full runs
tested larger memories. CPU is parent process time plus waited child user
and system seconds for forecast, recode and the two links, excluding
shared setup in this table. Each build includes 61,369 fixed bytes
(37,467 seismic samples, 4,573 breaks, 18,249 picture and 1,080 loader
and masks). The packed region includes the decoder, constants and 4,800
seismic header bytes. Four implicit picture zeros take no space.

| Plan | Points per byte | Words | Scale | Main | Packed at best | Columns | Other | CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| two-strong | 0 | 0 | — | 495559 | 13270 | 570198 | 570208 | 79.83 |
| state | 0 | 0 | — | 495399 | 13628 | 570396 | 570412 | 132.23 |
| recall | 128 | 0 | 0.5 | 494900 | 13932 | 570207 | 570201 | 206.76 |
| words | 0 | 512 | 0.5 | 494089 | 14430 | 569888 | 569905 | 254.58 |
| joint | 128 | 512 | 0.5 | 493878 | 14738 | 569989 | 569985 | 219.44 |
| wide-words | 0 | 2048 | 1 | 494039 | 14444 | 569861 | 569852 | 364.65 |
| wide-joint | 512 | 2048 | 1 | 494093 | 14732 | 570194 | 570208 | 330.77 |
| conditional | 256 | 4096 | 1 | 493809 | 14775 | 569953 | 569959 | 492.92 |
| medium | 0 | 2048 | 0.5 | 494010 | 14446 | 569825 | 569826 | 278.92 |
| large | 0 | 4096 | 0.5 | 493831 | 14432 | **569632** | 569647 | 380.95 |

Increasing the vocabulary at scale 0.5 recovered 63 then 193 more total
bytes. The large model saves 1,728 main bytes and spends 1,162 packed
bytes. The conditional hybrid saves a further 22 arithmetic bytes but
spends 343 more packed bytes. That comparison changes three parameters.
At fixed small settings adding retrieval to words saves 211 main bytes
and costs 308 packed bytes. The recall-only gain relative to state is
499 main bytes. This overlap helps explain why the two gains do not add.
Larger retrieval at the higher scale actually worsened the stream against
wide-words by 54 bytes.

The screen and all search batches including setup cost 2,825.671 CPU
seconds. Costs include hash checks, generating the GEO stream, compilation,
forecast replay, recoding, packing and verifying the inner handoff. Setup
and pair subtotals are nested. Jobs ran concurrently so wall times do
not add. The experiment reuses the existing seed and teacher trace.
Historical cache construction, interactive diagnostics, tests, Lean and
CI are outside these benchmark timings.

## Standalone verification and total research cost

We ran each of the following unmodified executables by itself in a fresh
directory with an empty environment and closed input via /dev/null.
All three exited successfully with empty stderr and exactly 3,141,622
bytes in manifest order. Byte comparison passed and stdout SHA-256 was
`3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`.
Other layouts and models have build and handoff checks only.

| Receipt | ELF bytes | CPU s | Wall s | Child peak KiB |
|---|---:|---:|---:|---:|
| [Control](two-strong-native.json) | 570198 | 1169.955 | 1184.117 | 757696 |
| [Joint](joint-native.json) | 569985 | 1225.280 | 1239.083 | 778652 |
| [Large](large-native.json) | 569632 | 2037.989 | 2476.756 | 777628 |

The winner's [fresh rebuild](rebuild.json) cost 341.921 CPU seconds and
matched byte for byte. ELF SHA-256 is
`c778063fd48e59e57c89a3daf4258e14a263fb001a72838577d2abfe371e12aa`.
[First](interrupted.json) and [second](retry.json) attempts on that digest
ended with signal 9 before output, costing 1,495.529 and 1,232.032 CPU
seconds. The host OOM counter rose during the second attempt. The counter
alone cannot identify a victim. The third run succeeded with unchanged
bytes. Total metered cost including failed attempts, control, hybrid,
winner, screen, all batches and rebuild was **10,328.377 CPU seconds**.
The larger vocabulary saved space at substantial runtime cost. The
optimizer ranks by total ELF size and remains opt-in.

## Proof-directed search

Run `python3 research/shortest_x86/frontier_cli.py followers obligations`
from the repository root with Lean 4.19.0. Append `NEW_DIRECTORY SEED CALGARY SIGNALS`
to rebuild both layouts per model in proof order and replay the selected ELF.
The no-path mode uses the full Calgary measurements and native receipts above.

[Obligations.lean](Obligations.lean) independently names ten models crossed
with both column choices. It also covers any nonnegative additional byte
charge on these bases, including repeated setup. It says nothing about new
model parameters, cheaper shared code, arbitrary native programs or other
search families. A candidate outside this domain requires a new proof.

Lean schedules every key whose fixed bytes plus main stream could beat
the verified control. All 20 survive this first bound. Conditional goes
first at 493,809 main bytes but its cheaper layout still costs 569,953.
The next model, large, supplies a 566-byte counterexample to two-strong.
Its 493,831 main bytes plus 14,432 packed and 61,369 fixed bytes total
569,632. The cheapest remaining layout costs 569,647. No new size record.

The generated Lean theorem assumes a valid winning replay and takes the
audited lengths as input. Python checks native receipts against the pinned
target. Removing a cheaper replay leaves its obligation unresolved. Missing
or repeated keys reject the evidence before certification. Only the
three previously replayed images can serve as witnesses in cached mode.
The 10,328.377 CPU seconds in the historical ledger include interrupted
attempts. The CLI reports current search costs separately. No certificate,
teacher signals or optimizer code are appended to the standalone file.
