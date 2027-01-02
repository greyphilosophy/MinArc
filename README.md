# MinArc

MinArc is an experimental lossless compressor for arbitrary byte streams. Its goal is universal compression. Give it a file without telling it the format, and let it learn which patterns are worth describing. The decoder needs only the archive and the software.

The starting point is **MinArc General 1.0-rc1**. It applies Jorma Rissanen’s Minimum Description Length (MDL) principle by charging each candidate for both its model and the data encoded with that model. A predictor that saves 100 bytes but costs 120 bytes to describe loses. See [research and credits](RESEARCH.md) for PTP-MDL and other foundations.

Universality is a research goal. No lossless compressor can shrink every input, and MinArc has no proven asymptotic guarantee. For incompressible data it can store the original bytes plus framing.

**Use trusted archives only.** The experimental decoder has no resource sandbox. Keep originals until you verify recovery.

## Neural candidates in General

Rebuild with `bash core/build.sh`. Both ordinary automatic compression and
the default Linux x86-64 standalone search compare three neural candidates
for 32 KiB through 64 MiB inclusive. General applies this range per member,
and standalone search applies it to the whole input.

* `neuralMatch` uses eight recurrent experts, different learning rates and
  context lengths, and a verified four-byte match with continuation.
* `neuralSparse` keeps eight experts active and chooses another eight of
  sixteen from prior bytes. It adapts learning rates using prediction
  errors and replenishes an eight-byte phrase table as novelty changes.

The third candidate synthesizes one of `synth8`, `synth16` and `synth32`.
For each preceding byte, count successor bytes in the first 64 KiB,
breaking ties toward the lowest byte. Each distinct modal successor gets a
coordinate across eight experts. Choose the least listed width that fits.
The 256-byte routing table, one boundary count byte and four bytes per
boundary are part of the coded price. A spectral layer tracks residuals
over 64, 256 and 1024 bit decisions and learns from completed decisions.

For concatenated documents, `sfx --regions lengths.json` supplies explicit
lengths. Without lengths both paths use form feeds with at least 4096 bytes
on either side. Up to 255 cuts per member are recorded. At a cut, reset
recurrent activations and retain embeddings. Keep output weights if
neighboring byte histograms overlap by at least half, otherwise halve them.
State does not cross separate archive members or invocations.

`sfx --lean` checks the measured minimum and selected width against the
reported modal count. The capacity theorem applies to separate coordinates
for each observed mode. It makes no claim of optimal neural width for the
file. The host measures the table and checks actual executable replay.

All three train during decoding, without a Calgary dictionary or saved weights.
They add three full encodes and can increase memory and runtime substantially.
The larger profile reserves 72 MiB for embedding rows alone.
Run `python3 test_general_neural.py` after building.

For a self-extractor use `python3 minarc.py sfx source output.run`.
Selection counts the complete executable and checks recovered stdout
against the source. The separate `--portfolio` menu is unchanged.
Ordinary `compress` prices the member tag, profile byte and stream.
An MNAD archive needs the matching installed General helpers.
`--no-auto` disables automatic searches including these models.

## Automatic adaptive Hurwitz search

After `bash core/build.sh`, ordinary General compression screens recurring
byte pairs and runs to decide when to try Hurwitz predictors. On members
over 4 KiB it uses two prefix trials before considering a full encode.
A winning packet must be smaller and replay exactly. It needs the MNAC
reader and installed `core/hurwitz_codec` helper.

Use `--no-hurwitz` to keep the earlier automatic behavior or `--hurwitz`
to try all seven modes on members up to 8 MiB. See the
[selection rules, costs and benchmarks](research/shortest_x86/hurwitz/AUTOMATIC.md).

## Optional Guild search

Run `python3 minarc.py compress input.bin archive.min --guild` to compare
the normal General result with an additional menu of reversible 8 KiB
transforms and zlib. The optimizer simplifies recipes before compression
and retains the existing member on ties. A win requires the new MNAB
reader. Earlier archives retain their original interpretation. See
[the rules, wire format and measured results](proofs/GUILD.md).

## Automatic selection in General

Run `python3 minarc.py compress input.bin archive.min` for automatic selection.
After comparing the usual candidates, General screens each chunk using its
contents. It tries prefix alphabet packing for small alphabets and indexed
targets for sparse or dense bits in chunks up to 4096 bytes. Concentrated
lag differences, XORs or a shared high bit can trigger the portable version
of the x86 search below. It retains the first-page search (at most 198 evaluations) and
can reuse its program on later pages. For chunks larger than one page,
the [controller](proofs/CONTROLLER.md) samples up to eight positions and
can automatically run deeper searches there. It also checks the cost of
allowing each page to choose its own single instruction. Sampling can miss improvements, especially after a
change in data type. Every new winner must replay exactly and strictly
reduce the complete member size. Automatic wins can require MNA7–MNA9 or MNAC.

The JSON `auto` section reports attempts, skips, winners, transform
evaluations, selection CPU nanoseconds and both archive sizes including
framing. Use top-level `cpu_s` for the complete job. See the
[five synthetic comparisons](evidence/automatic-general.json).
`--no-auto` restores the earlier selection policy. Explicit member codec and
model flags also bypass this screen. Thread and chunk settings still
allow automatic selection. Running the emulation-backed beam on every page,
persistent predictor banks and whole-file search remain opt-in. Slim
is unchanged.

## Optional masked arithmetic search

Use `python3 minarc.py compress input archive --walsh` to compare a compact
15-bit adaptive coder against the complete General archive on inputs from
one byte through 8 MiB. The existing result wins ties and remains the only
candidate on larger inputs. MNW1 archives require this updated reader.
This whole-file comparison runs after member selection. Use
`--no-auto --walsh` to compare against the earlier member policy.
See [measurements and wire format](proofs/WALSH.md). The
[Calgary standalone search](research/shortest_x86/dequant/stream/README.md)
prices the full Linux executable separately.

## Optional x86 search in General

After building General, you can ask the encoder to search byte transforms
and lag predictors. The standard encoder, decoder and Slim need no extra
packages. Install the optional packages in your Python environment to run
this search.

```sh
python3 -m pip install -r research/shortest_x86/requirements-search.txt
python3 minarc.py compress input.bin archive.min --x86-search
python3 minarc.py decompress archive.min recovered.bin
cmp input.bin recovered.bin
python3 -m unittest test_x86_general
```

The encoder emulates fixed x86-64 kernels over the entire one-byte and
two-byte input domains. It matches their outputs to the 22 existing V
operations. Per 4 KiB page it explores up to three operations, retaining
four distinct results per depth. This is a heuristic search. Its [shared
frontier](optimization/semantic.py) merges identical intermediate bytes.
A candidate must beat the incumbent member including control and payload
bytes and replay exactly before selection. Ties preserve the old member.
The [Lean result](proofs/X86General.lean) covers this selection step under
unchanged framing. Whole-archive optimizations run afterwards.

The JSON field `x86_search` reports prior, proposed and selected bytes
including headers and frames, plus pages, evaluations, aliases and winning
members. A win can select MNA7 or a later compatible container. No x86
instructions, emulators or external weights are embedded. The portable
V decoder handles recovery.

The [five synthetic regression cases](evidence/x86-general.json) record complete archive sizes, CPU and wall times, memory use and recovery hashes.

The [standalone optimizer](research/shortest_x86/DISCOVERY_ENGINE.md)
also supports bounded raw program search, Z3 checks and Calgary research
through `python3 -m optimization.x86 --help`. Those experiments stay
separate from routine compression. Their bounds apply to their stated
machine profiles.

## Smallest standalone executable

General compares complete, statically linked Linux x86-64 self-extractors.
Each prints the original file to standard output. For inputs from 8 KiB
through 64 MiB the standard SFX search automatically tries three [Guild transform
finalists](proofs/SFX.md#automatic-guild-search) and six [numerical prediction
finalists](proofs/SFX.md#numerical-inference). The executable price includes
the decoder, coefficients and compressed errors. No Guild flag, database or installed reader is needed.
ARM64 Linux builders can use the x86-64 cross toolchain and QEMU.

```sh
bash core/build.sh
python3 minarc.py sfx input.bin restore --lean > prices.json
./restore > recovered.bin
cmp input.bin recovered.bin
python3 minarc.py sfx input.bin restore --verify --lean
```

The [SFX certificate](proofs/SFX.md) covers the exact list of eligible
builds for this input and toolchain. Extraction needs only the executable
and a compatible Linux kernel. Run only executables you trust.

The [compact local switching reader](proofs/COMPACT_SWITCH.md) recovers
the full Calgary byte stream from a 632,336-byte executable on the measured
build. The 9,268-byte reader cost includes the ELF headers.

With known region lengths, add `--regions lengths.json` to both SFX commands.
The [structured search](proofs/STRUCTURED.md) tries five additional builds
and keeps every eligible prior candidate. Only the builder reads the JSON array.

Add `--causal` to include [five more predictors and transforms](proofs/CAUSAL.md).
It enables structured search, treating a nonempty input of up to 64 MiB as
one region unless you supply lengths. Use the same flags for verification.

## Formal research

[Lean-generated arithmetic transforms](research/gln/README.md) adds the opt-in
`python3 minarc.py gln input.bin restore.run` experiment for compact OCM1.
Add [`--mixer`](research/gln/MIXER.md) to predict the original data with
extra causal contexts. This saved 637 bytes on the Calgary OCM1 test.
Use [`--switch`](research/gln/SWITCH.md) to compare all 32 context subsets
in compact OCSW. [`--decoder`](research/gln/DECODER.md) also searches six reader
profiles per subset and reached 631,641 bytes on full Calgary.

[Learning and alphabet proofs](proofs/LEARNING.md) covers the experimental
alphabet grammars, continuous training and five final predictor fits.

[Reversible region programs](proofs/EXPANSION.md) adds `--expand PLAN.json`
to General for single-chunk inputs. It compares layouts and predictors with
the ordinary winner and uses MNX1 only for strict improvements.

[Insufficiency certificates](proofs/INSUFFICIENCY.md) adds a General audit
that tests five restrictions against exact Calgary reconstructions and the
pinned 511909 reference.

[Set relationships and certificates](proofs/SETS.md) adds `--sets` to General.
It checks a minimum-cost partition of raw bytes and eligible prediction guidance.
A winning set member requires MNS1.

[Target families](proofs/TARGETS.md) adds `--targets` to General. It searches
for low-cost sets and reversible routes into them. A winning target member
requires MNA9.

[Transform search and optimality gaps](proofs/FRONTIER.md) adds `--frontier 2`
to compare reversible descriptions through depth two. The CLI reports a
lower bound and actual archive size. A new winning member requires MNA7.
The page audit can also check if a particular representation is reachable.

[Reconstruction plans](proofs/RECONSTRUCTION.md) adds `--reconstruct` to General.
It compares adaptive recurrences and dependency-checked block schedules against
the current encoder. Only a strictly smaller winning member requires MNA6.

[Causal generators](proofs/CAUSAL_GENERATORS.md) add `--generators`
to General. The optional search uses decoded history and paid parameters
to generate predictors shared across blocks. A winning G page in mode 4
requires the updated reader.

[Shared reconstruction](proofs/STEINER.md) adds `--steiner` to General.
It retains the normal selection and compares the legacy graph pages with
a bounded shared predictor search. New G page mode 3 needs an updated
General reader. The search is opt-in and uses no trained model.

[Witnesses and certificates](proofs/WITNESS.md) formalizes five bounds and compares complete Calgary packages.

[Optimal local switching](proofs/SWITCH.md) adds a packet with an exact minimum over four forecasts on five fixed grids. New switched archives use MNA5.

[OCM4 and Adaptive5](proofs/OUTCOME.md) join the bank as restart-local alternatives. New winning packets require an MNA4-capable reader.

[The synchronized predictor bank](proofs/BANK.md) adds `--bank` to General. It tries all residual options plus six persistent predictors. Persistent packets were introduced in MNA3.

[Shared prediction errors](proofs/RESIDUAL.md) describes an opt-in General encoder. Build the native tools and pass `--residual` to compress. If a new mode wins, the archive requires an MNA2-capable reader.

[Competition bounds](proofs/COMPETITION.md) explain the 88 million byte target and when shared corrections beat separate ones.

[Joint optimization](optimization/README.md) compares plans with shared setup costs and emits Lean certificates for finite menus.

[MinArc V1](proofs/LANGUAGE.md) is a separate Lean specification of a bytecode language and an exact reference encoder. [V2](proofs/ADAPTIVE.md) adds adaptive context mixing while preserving every successful V1 program. The shortest-program guarantees apply within each language. These proofs do not certify the Python CLI or Flex Joint 2.

## Quick start

Build from source on little-endian x86-64 Linux with Python 3.11+, GNU C++17, OpenMP and zlib headers. On Ubuntu install `g++`, `zlib1g-dev` and a suitable `python3`. Keep assertions enabled.

```bash
bash core/build.sh
python3 selftest.py
python3 minarc.py compress README.md sample.min
python3 minarc.py test sample.min
python3 minarc.py decompress sample.min recovered.md
cmp README.md recovered.md
```

Choose new destination names. The CLI refuses overwrites, including links. It stages results beside the destination and publishes by hard link, so use a local filesystem with hard-link support. Archives contain file contents only. They omit paths, permissions and timestamps. Digest and CRC checks help catch accidental damage.

Use `-j 1` through `-j 16` to set the OpenMP thread limit for the job. The default is four. Multiple threads primarily help on multi-region operations. `--chunk-mib 1` through `--chunk-mib 64` controls ordinary compression with a default of eight. Small chunks bound the fitting cost and can weaken compression by resetting history more often. Keep space for the output and temporary data. The test command decodes to a temporary file before discarding it. The CLI emits a JSON receipt with sizes, output digest, whole-process CPU seconds including children, elapsed seconds and peak individual RSS in KiB. Use `MINARC_VERBOSE=1` for native logs.

## How General chooses

The core uses the Flex Joint 2 optimizer. It fits a dyadic probability tree on bit history with time splits, measures the model transmission cost, and can reprice and splice competing fits. It evaluates explicit, MS5 and Aspen tree encodings, fixed and adaptive payloads, per-stream mixing, and extended predictors on the chosen tree. The extension adds multiple matches, interrupted-match and word hints, and eight adaptive context predictors. The winning candidate must pay for its model, payload, framing and stream endings. Search is finite. There is no global optimality claim.

The wrapper stores a single repeat byte for long constant chunks, stores tiny inputs or unprofitable members literally, and can fall back to literal storage on an oversized fit queue. A typical nontrivial fit uses hundreds of MiB. The 8 MiB default limits a bit-position queue to 512 MiB before other structures. Allow several GiB for larger workloads. Compression can be slow on highly repetitive data with deep trees.

General can restore General and Slim MNA1 archives and the exact historical enwik9 FlexFeedback archive. It does not use the fitted enwik9 preset to encode. The historical Joint 2 archive was fit globally. Its 168,610,780-byte result does not predict the size obtained with independent MNA1 chunks. The native research reader under core also understands trusted legacy PT02, MS05, MR03 and FJ family streams. Legacy literal streams lack integrity checks, so use the public CLI for new files.

### Whole-file fitting and adaptive feedback

Use `--global-tree` or `--feedback` to compare [whole-file Joint 2 and adaptive tree offers](proofs/FLEX_FEEDBACK.md) with the existing archive, including OCM1. The latter flag includes both searches.

### Online context mixing

Standard compression tries OCM1 and [OCX1](proofs/GENERAL_EXPERTS.md) together for each nonconstant chunk of at least 128 bytes. The encoder compares complete packets against the ordinary Joint 2 result and the literal fallback. At 32 KiB and above, [JX01](proofs/JOINT_GENERAL.md) also searches reversible representations and predictors by region. The [adaptive search](proofs/ADAPTIVE_GENERAL.md) refines image boundaries, screens predictors, and tests a move-to-front word dictionary. The [weight search](proofs/GENERAL_WEIGHTS.md) prices ten causal weight recipes against OCX1 on ordinary groups of at least 32 KiB. General also [searches weight programs](proofs/WEIGHT_DISCOVERY.md) and prices two finalists including their descriptors. The [arithmetic optimizer](proofs/ARITHMETIC_FIT.md) adds residual-guided calibration and sensitivity-based model pricing. [Mode 17](proofs/DECODED_GRADIENT.md) learns six tables from decoded bits and uses derivatives to tune their update rates. The [joint rate search](proofs/WEIGHT_GEOMETRY.md) also tests interactions between all six tables and prices sparse, rank-one and mixed-precision rate descriptions. Route 7 and prediction modes 5–17 and 64 require a compatible reader. This adds substantial CPU time. Use `--no-joint` to retain OCX1 without this search, `--no-experts` for OCM1 compatibility or `--general-only` to disable all online candidates. Rebuild with `bash core/build.sh` before decoding new archives.

[Cross-channel image prediction](proofs/COLOR_CHANNELS.md) adds JX01 modes 31–40
for compatible baseline and progressive JPEGs, indexed BMPs and true-color
BMPs. General selects them by full member cost. Run `bash core/build.sh` to
update both native helpers before decoding archives that use these modes.

[Progressive JPEG and screen prediction](proofs/IMAGE_REFINEMENT.md) extends
the default image search with progressive scans, reversible palette ranks
and pixel copies for CAD and other graphics. Rebuild both native helpers
to decode JX01 modes 28–30.

The [image competition](proofs/IMAGE_MODELS.md) uses JX01 modes 18–40 for
whole images and [41 for raster patches](proofs/JX_MODES.md). The reader
also accepts legacy raster mode 17. Ordinary mode 17 still selects the
six-rate learner. Rebuild before exchanging new mode 41 archives.
General can use causal patch matches for one-bit regions, spatial and color
models for BMPs, and coefficient contexts for baseline JPEGs. Each new
candidate must beat the prior complete member. Rebuild the reader for these
modes. The existing opt-outs also disable image search.

An OCM1 member starts with ASCII OCM1, uint32 raw length, uint32 CRC-32 of the original bytes (both little-endian), then one terminated arithmetic stream. The predictor resets for each member. Twenty-three hashed count predictors and one match predictor feed four adaptive weight sets. Extra encoding work and the decoder binary are outside the stored-byte objective. The direct whole-file research tool below still produces native Flex Joint packets.

[Selection proof](proofs/OCM1Selection.lean) covers the MNA1 size comparison with identical chunking and retained candidates. Native round trips and probability traces are tested separately. Run `python3 test_online.py` and `python3 test_trace.py` after building. Use Lean 4.19.0 to check the proof.

## Tests and measurements

See [historical results](RESULTS.md) for paired CPU, size and memory measurements. The evidence directory separates release-candidate runs from earlier full-corpus records. Run `python3 benchmark.py /path/to/enwik9 > my-run.jsonl` for the seven-file comparison for this edition. It reads the local Bash executable for one sample. The results are not directly comparable if sample hashes differ.

## Ordinary archive format

MNA1 uses little-endian integers. The 48-byte header contains four magic bytes, uint64 source length, uint32 maximum chunk bytes and the 32-byte SHA-256 of the source. Each chunk uses uint32 uncompressed length, uint32 stored length, the 32-byte digest of its stored member, then the member. A member is a zero byte followed by literal data, ASCII R followed by one repeated byte, or a native MinArc packet. A literal chunk therefore adds 41 bytes beyond its data and the shared file header. Empty files contain the header only. The exact FJX2 reference remains in its original format. These formats have no implied compatibility with the unrelated MAR1 reader.

## Research priorities

1. Compare fixed chunks with variable boundaries on mixed files. Charge for boundary metadata and lost history.
2. Test sharing models across chunks. Count every byte the decoder needs and measure peak memory.
3. Reduce the cost of trying multiple predictors. Report encode and decode CPU separately alongside total archive size.
4. Define a source class and study redundancy as input size grows. Keep empirical results separate from proofs.

[Contributions](CONTRIBUTING.md) are welcome. This repository contains General only. Slim and earlier enwik9 experiments appear in the historical measurements for comparison.

## License

[MIT](LICENSE). External libraries retain their own licenses.

## Whole-file Flex Joint 2 experiment

To test whether a shared model beats independent chunks, use the native optimizer directly after building. It considers one fit over the file, with separate payload regions of up to 64 MiB. The fitter accepts up to 1 GiB of input and can fall back to literal storage if a history queue exceeds 125 million entries. Larger inputs bypass fitting. Memory use can greatly exceed input size.

Run in a fresh directory containing the checkout files. The raw packet lacks the MNA1 wrapper and its SHA-256 checks. Use only trusted local data and verify recovery with the native reader.

```bash
set -C
python3 core/pack.py README.md whole.fj
OMP_NUM_THREADS=4 core/restore whole.fj > whole.md
cmp README.md whole.md
```

For a fair comparison, report the framing difference separately. Below the default chunk size, ordinary modeled inputs already get a single fit. Larger mixed inputs may benefit from resets, while repeated structure across boundaries may favor a shared model.

## Experimental minimum-size partitions

[Lean-checked partition search](proofs/README.md) compares one shared fit with every partition on a specified boundary grid, up to 1 GiB per member. It minimizes total archive bytes. Only the encoder needs Lean. After building the native tools and installing the toolchain from `lean-toolchain`, try

```bash
python3 optimal.py README.md research.min --grid-bytes 4096
lean research.min.lean
python3 minarc.py decompress research.min research.md
cmp README.md research.md
```

Use new destinations. This experiment writes MNP1 and a separate proof file. Ordinary `minarc.py compress` uses fixed chunk boundaries. The proof concerns the recorded candidate sizes. It establishes neither the correctness of the native codec nor a minimum across all possible compressors.

General also supports [named computations and bounded iteration](proofs/ABSTRACTION.md) in the optional MAB1 format.

## Alphabet and executable portfolio search

Build with `bash core/build.sh`. On arbitrary input, `compress --alphabets`
adds the [recursive alphabet](proofs/ALPHABET.md) to the predictor bank.
`compress --derived-alphabets` also tests [causal supports](proofs/DERIVED.md).
The MNAA wrapper identifies either winning extension. MNA9 keeps its existing
target-family meaning. Old packets win ties. These options require the updated
reader only when a new member wins.

On Linux x86-64, the optional portfolio compares complete executable sizes.
The unstructured search builds seven readers. Supplying region lengths adds
five more readers using the existing record transforms. Every product has
three layout choices. This profile is separate from the wider `--causal`
search and accepts nonempty inputs up to 64 MiB.

```sh
python3 minarc.py sfx input.bin restore --portfolio --lean
python3 minarc.py sfx input.bin restore --portfolio --lean --verify
python3 minarc.py sfx input.bin structured --portfolio --regions lengths.json --lean
python3 research/portfolio.py /path/to/calgary new-results-directory
```

See [the experiment and proof scope](proofs/PORTFOLIO.md) for price and
replay details. The executable outputs concatenated bytes on standard output.
The MFD1 archive benchmark additionally preserves filenames and lengths.
### Adaptive memory search

General also tests [confidence-dependent learning and retention](proofs/LEARNING_DYNAMICS.md)
on the same ordinary groups as the joint rate search. Rebuild the native
reader with `bash core/build.sh` before decoding JX01 mode 65. The
new reader continues to decode previous modes. Slim is unchanged.

### Optional PAQ-inspired models

Build with `bash core/build.sh`, then use
`python3 minarc.py compress input output.mna --paq` in General. This adds an
online structural predictor and reversible file filters to the existing member
competition. Old packets win ties. Compression takes an extra online pass.
Readers predating this option cannot read winning OCP1 or OCF1 packets.
Omit the flag for legacy output. See [the comparison and measurements](PAQ.md).

### Gated forest and recursive formats

General's optional `--forest` flag compares two more complete packets on
members of at least 4096 bytes. OCF2 adds a three-graph dynamic Markov
forest, three quantized recurrent cells, sparse substitution-tolerant
matches and context-specific readouts. OFT1 recursively compares format
filters, byte-class splits and leaf compressors. Use `--paq --forest` to
also keep all standalone PAQ-inspired offers. Both flags require updated
readers when new packets win. Earlier archives retain their decoding rules.

Build with `bash core/build.sh`, then try
`python3 minarc.py compress input output.mna --forest` and
`python3 minarc.py decompress output.mna restored`.
The [benchmark driver](research/bench_forest.py) compares these offers
against a saved one-member incumbent and a separately installed PAQ8PX.

### Inferred bilevel images

After rebuilding with `bash core/build.sh`, use `python3 minarc.py compress INPUT OUTPUT --spatial`
to compare eighteen spatial models, including five optional pixel predictors and their combination, against the incumbent for eligible General chunks.
Older readers need an update for SPB1. See [geometry discovery, costs and proof scope](proofs/SPATIAL.md).
