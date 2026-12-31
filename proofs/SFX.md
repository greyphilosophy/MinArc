# Smallest standalone image in the tested profile

Use `python3 minarc.py sfx SOURCE EXECUTABLE --lean` from the repo after
`bash core/build.sh`. The target must be new. Save stdout as JSON for the
measurements, hashes and Lean claim. The image writes one file's contents
to stdout. It stores no path, permissions or timestamps. Old archive
commands and formats remain available at their existing prices.

Build on Linux x86-64 with Python 3.11+, GCC/G++ 12 or newer, GNU binutils, static
libstdc++, libc and zlib development libraries, and the pinned Lean for
`--lean`. The working volume must permit execution. The builder reads
the source into memory, supports up to 1 GiB and may require many times
the input size in memory and temporary storage. The native models have
large fixed memory costs. No installed MinArc, compiler, interpreter,
shared library or certificate is needed to extract. Only run trusted images.
The compact decoders assume an unmodified packet.

ARM64 Linux cross-builds need host GCC and G++ for the encoders, the
`x86_64-linux-gnu-gcc` and `x86_64-linux-gnu-g++` toolchains and working
x86-64 execution through binfmt_misc (tested with QEMU). The native outcome
candidates for 1–64 MiB inputs also require the target's static libstdc++,
libc and zlib development files. The builder never skips a required reader
when dependencies are missing. Output is always Linux x86-64.

## Automatic Guild search

For 8,192 through 67,108,864 bytes, standard, structured and causal searches
retain three transform finalists and six numerical finalists. Smaller and larger
inputs retain the previous profile. The separate fixed `--portfolio` contest
is unchanged. The archive command's `--guild` switch does not apply to SFX.

For each of LZ, order zero and order one, preserve the first-block nominee
from the original [menu](GUILD.md) using payload, program length and lexical
order. Add the two best distinct programs from the expanded menu with
gather, history and pointwise compositions. Screen the first, middle and last
complete aligned 8 KiB blocks, removing duplicate offsets. Score mean excess
payload bits over the per-block minimum plus one bit per operation. Keep
overlapping nominees only once. Re-encode the whole input, resetting at
each block boundary and leaving the short tail untransformed.

Each finalist records every full-image offer in its group. Lean checks the
minimum over the offers and then over all finalists. The ordinary builder
replays each finalist. An image that loses within its group has only a
measured price. A bad finalist aborts the build.

Compile each inverse into its own reader, combining consecutive gathers into
one inverse index calculation per byte. `MinArc.Guild.Planes.inverseIndex` in
[GuildPlanes.lean](GuildPlanes.lean) establishes the rotation formula for
all 13 residues. There is no transform interpreter or external dictionary
in the image. The measured reader includes any code for this particular
inverse. A prior winner on a tie incurs no added bytes. The `-guild-numerical`
profile suffix identifies the expanded search. `--verify` compares against
the current minimum, which may have changed since a previous release.

Run `python3 -m research.bench_guild_sfx` after the core build. It uses the
same inputs as the archive comparison, checks Lean, deletes the input and
runs the chosen image from an unrelated directory with an empty environment.
The [initial transform-only run](../evidence/guild-sfx.jsonl) used ARM64 Ubuntu, GCC
13.3.0 targeting x86-64, QEMU 8.2.2 and Lean 4.19.0. Timings include
emulation. Each row contains the tested image prices, input and output
hashes, encoder search times, replay times, peak process KiB and claim.

| Input | Previous ELF | Best Guild reader | Guild payload | Selected ELF |
|---|---:|---:|---:|---:|
| Text | 6,841 | 483 | 8,790 | 6,841 |
| Binary | 6,607 | 458 | 6,460 | 6,607 |
| Mixed | 18,843 | 467 | 18,424 | 18,843 |
| Repetition | 338 | 612 | 257 | 338 |
| Noise | 16,619 | 501 | 16,512 | 16,619 |
| Interleaved columns | 8,512 | 501 | 702 | 1,203 |
| Float32 waves | 13,534 | 789 | 9,335 | 10,124 |

The two structured diagnostics account for all 10,719 bytes saved. The
mixed case illustrates the effect of charging the reader. Its 18,424-byte
payload looked competitive, but its 18,891-byte image lost by 48 bytes.

## Numerical inference

This is a standalone implementation of the Guild two-tap predictor.
Fit separately on the same distributed blocks. Deduplicate identical
layouts and coefficient sets and test each continuously over the full input. It tests signed 8-, 16- and 32-bit words
and binary32 with both byte orders where applicable. For each alignment,
a correlation screen nominates three row widths up to 128. Each column is
predicted from its previous value and either the same column two rows back
or an adjacent column in the preceding row. Least squares fits two signed
Q28 coefficients per column. The encoder also tests the Blacksmith
refinement that clears twelve low bits of each coefficient. A zlib estimate
on the sample ranks layouts. This selects one model per window. The standalone reader needs no zlib
for this route.

The first two rows use prediction zero. Errors are differences between
word bit patterns modulo the word width. Compare ordinary errors with a
zigzag representation of signed errors. Each variant transposes errors
into byte planes while preserving unaligned prefix and tail bytes. Prepend
the coefficient pairs as little-endian int32 values, then compress this
entire stream with each of LZ, order zero and order one. The layout and
inverse are compiled into the reader. The reported coefficient count is
the size before coding and is already included in the measured payload.

The binary32 reference uses exact integer units of 2^-149. A five-limb
accumulator covers the full finite range, with exceptional words valued
at zero for future predictions. The original words survive in the errors.
The smaller floating-point reader is eligible only if binary64 evaluation
followed by binary32 rounding agrees bit for bit with every reference
prediction in the file, without negative zero or exceptional inputs.
Contraction is disabled. The ordinary SFX build executes each finalist
and compares its entire output with the source.

[GuildPredictive.lean](GuildPredictive.lean) establishes modular recovery,
zigzag inversion and the sufficiency of agreement on the encountered
histories. [SFX.lean](SFX.lean) checks the expanded price table against the
previous menu. These proofs do not certify fitting, the C implementation,
floating-point hardware or the compiler.

### Measured numerical results

Run `python3 -m research.bench_guild_sfx` after the core build. The
[recorded comparison](../evidence/numerical-sfx.jsonl) uses the previous
transform-inclusive SFX minimum as its baseline. The same ARM64 and QEMU
setup described above was used, with no external reader or data files.

| Input | Prior ELF | Best numerical ELF | Selected ELF |
|---|---:|---:|---:|
| Text | 6,841 | 20,508 | 6,841 |
| Binary | 6,607 | 7,637 | 6,607 |
| Mixed | 18,843 | 23,237 | 18,843 |
| Repetition | 338 | 844 | 338 |
| Noise | 16,619 | 17,240 | 16,619 |
| Interleaved columns | 1,203 | 9,128 | 1,203 |
| Float32 waves | 10,124 | 2,224 | 2,224 |

Only the sine-wave diagnostic improved. Its winner used 784 reader bytes
and 1,440 payload bytes including the coefficients. The aggregate reduction
from 60,575 to 52,675 bytes reflects this particular input mix. The search
costs extra time even when the original winner is retained.

## Claim and trust boundary

[SFX.lean](SFX.lean) defines the ordered list of eligible builds. There is
one deterministic candidate per route for a fixed source, compiler, flags,
native binaries and environment. A build or reconstruction failure aborts
the search. Each candidate runs separately and its entire stdout must equal
the original bytes. MinArc keeps the first smallest file. A hard link
publishes those same bytes only after all requested checks pass.

Every price is the final file length. Payload is the exact embedded stream.
Reader is the difference, including ELF headers, decoder, linked code,
alignment, any padding, and specialized constants. No outer selector or
common decoder is assumed. The optional report is audit evidence, never
read by the image. Shipping it would incur its own additional byte cost.

`--lean` checks the concrete table against the profile before publication.
`sound` proves complete coverage, membership and minimality for the checked
row. `optimal` lifts that result to actual images assuming faithful measurement
and the recorded recovery tests. `extend` proves that retaining a previous
image unchanged while adding an alternative cannot raise the minimum.
Compiler correctness, SHA-256, ELF execution and the native encoders are
outside the proof. Without Lean the same search emits the checkable claim
and reports `lean_checked=false`.

To independently repeat the measurements run the same command with
`--verify --lean`. It rebuilds and tests every route in a private directory
and compares the existing executable byte for byte to the new winner.
It never launches the supplied executable. Use the same toolchain and
inputs. A change in code generation can change the winner. The claim
alone cannot authenticate a file or validate an untrusted report.

## Eligible builds

* Literal bytes are always eligible. Empty files use this route alone.
* For nonempty inputs try the shortest repeating prefix (including a partial
  final repeat), a byte-oriented LZ parse, and eight binary arithmetic
  models. The latter use hashed contexts of 0, 1, 2 or 4 previous bytes,
  both directly and after first differencing modulo 256.
* From 4 KiB through 64 MiB also try OCM1. The reader uses the same
  [online model](../core/online_model.h) with fixed arrays and a specialized
  length, omitting the ordinary packet header.
* From 1 MiB through 64 MiB also try OCM4, Adaptive5 and local switching.
  These embed the complete outcome packet and link the existing decoder
  statically. The lower threshold limits the cost of large native readers.
  The upper threshold is the existing member limit.
* In that same range, v2 also builds a [freestanding local switching
  reader](COMPACT_SWITCH.md) from the same packet. All v1 candidates
  remain eligible. The Lean checker rejects a v1 table missing this row.
  For a v1 audit use the original revision and toolchain.

The list excludes other processors, executable layouts, compilers, predictor
settings, arbitrary program synthesis and the other MinArc archive modes.
The cheapest general-purpose archive can have a different reader price.

The LZ dynamic program considers literal runs of 1–128 bytes costing
one tag plus data and overlapping matches of 3–130 bytes costing one tag
and a 16-bit distance from 1 to 65,535. Equal triples share a hash chain.
Each newly reachable length needs just one witness since all distances
have equal price. `tokenBound` proves the generic path lower-bound rule.
The C implementation is tested against a small independent oracle.
The executable certificate compares the resulting image for this encoder,
without assuming a verified implementation of that recurrence.

## Development checks

Run `python3 -m unittest -v test_sfx` and `python3 research/sfx_bench.py`.
The latter generates five tuning cases and emits input hashes, exact
prices, process memory and CPU and elapsed seconds. It repeats recovery
after deleting the input. These are development checks on a single stream
per input. No held-out performance claim is made.

Linux x86-64, GCC 14.2, GNU ld 2.44, Lean 4.19.0. The baseline embeds the
original in the literal reader. Total build times include trial decodes and Lean.
Peak KiB is the largest process RSS. Times are seconds.

| Case | Input | Literal ELF | Winner | ELF | Build CPU / wall | Decode CPU / wall | Peak KiB |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| text | 4890 | 5121 | lz | 902 | 2.87 / 2.70 | 0.00053 / 0.00046 | 445020 |
| binary | 2048 | 2279 | delta0 | 559 | 1.44 / 1.28 | 0.00071 / 0.00063 | 442376 |
| mixed | 4348 | 4579 | lz | 2580 | 2.43 / 2.27 | 0.00069 / 0.00063 | 444924 |
| repeat | 8192 | 8423 | period | 309 | 2.30 / 2.16 | 0.00051 / 0.00044 | 442612 |
| noise | 2048 | 2279 | literal | 2279 | 1.77 / 1.54 | 0.00086 / 0.00070 | 438436 |
