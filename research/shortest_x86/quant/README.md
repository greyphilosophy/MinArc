# Quantized online correction

Run from the root on Linux x86-64 with GCC 14.2 and Python 3.12.

    python3 -m optimization.x86 quant NEW_DIR INCUMBENT FORECAST CALGARY

Use the 570198-byte suffix winner and its 72089984-byte forecast (generate
with the suffix build command). Both digests are checked. CALGARY holds
the fourteen originals. The command runs the winning executable locally.
Use trusted inputs. No change to General or its archive format.

Each plan lists table size, discarded confidence bits, weight grid in
256ths, strength reduction flag, learning divisor and error feedback flag.
The table is indexed by history XOR confidence. Quantization changes
values, with int storage and zero initialization. No weights ship.
The update retains the division remainder when enabled, losing any
overflow at weight saturation. No-feedback divisors above 32767 freeze
the zero state. Screen 162 plans on 524288 decisions and exclude unchanged
prefixes from promotion. Take the largest estimated saving per grid and
feedback setting, then replay all six across 18022496 decisions.
These are coupled choices, not controlled estimates of each factor.
For each nonunit grid also cancel the shared factor in the division and
compare complete decision digests. This is an algebraic simplification,
with no guarantee of fewer instructions after compilation.

| Best per group | Main | Packed | ELF |
|---|---:|---:|---:|
| Control |495559|13270|570198|
| Without feedback |496581|13345|571295|
| Feedback |495670|13351|570390|
| Best estimated stream |495654|13372|570395|

The eight-cell feedback plan loses 111 stream and 81 packed bytes.
Fixed costs are 37467 seismic body, 4573 side, 18249 raster and 1080
loader. The packed column already includes the 4800 seismic header.
Prices.lean proves the minimum across 22 builds, including both layouts.
Quant.lean covers grid bounds, indexing, conditional replay equivalence,
feedback arithmetic and cancellation on magnitudes. The tests check the
ledger and compare both implementations. No machine-code correctness or
optimality outside these builds is claimed. Only the winner undergoes
standalone verification. This is a residual experiment on a fixed teacher.

Final search cost was 193.224 CPU seconds (225.914 wall, maximum child
RSS 91520 KiB). The screen and build subtotals are included. Two preliminary
searches cost 43.662 and 36.919 CPU seconds. Preexisting cache generation,
development, tests, proofs and CI are excluded. Native costs are separate.

## Standalone evidence

The rebuilt winner compared byte for byte equal to the saved 570198-byte
control. Its SHA-256 and the digest of the manifest-order concatenation
of the 14 independently checked originals match [the prior successful
standalone receipt](../suffix/native.json). This verifies the identity
of the previously tested program and expected output. Fresh execution
did not complete. Two overlapping attempts ended with signal 9 without
CPU receipts. A separate attempt also received signal 9 after 1019.980
wall seconds, 819.941 CPU seconds and 685632 KiB peak child RSS. Cause
unknown. Total measured research CPU including pilots and that attempt
is at least 1093.746 seconds. The earlier successful replay is excluded.

## Screening before training

The prefix screen now synthesizes the 27 no-feedback rows with divisors
above 32767. Starting at zero, every signed error has magnitude at most
32767, so truncating division leaves every bank at zero. This saves
14,155,776 prefix updates. It only settles forecast equivalence. A shorter
encoding of the same forecast can still improve the complete executable.
The remaining prefix ranking is heuristic.

For width searches, call region.training_jobs(menu, incumbent_bits) before
fitting. Split the menu by architecture, quantizer, serialization and decoder.
For each entry prove disjoint lower charges D (decoder), M (model), a*n
(weights) and payload at least max(F, P-g*n) for every permissible fit.
Include headers, padding and other bytes in final scores. Use zero for
unknown lower charges, including shared or compressed weights without a
proven minimum. Use P=0 if no gain bound is known. Loss estimates and
sampled gradients cannot establish a bound on emitted bits.

With B incumbent bits the two integer inequalities are
a*n <= B-1-D-M-F and (a-g)*n <= B-1-D-M-P. Negative slopes give lower
limits by ceiling division. Zero slopes accept or reject the entire interval.
The example in Region.lean leaves just width 6 of 202 architecture/width
pairs. This is a synthetic example. The online correction has no shipped
weights and does not assume a gain curve.

Region.lean proves necessity and a conditional minimum theorem. To use it,
define valid with exact reconstruction and full coded costs, exhibit the
incumbent, cover every valid alternative and discharge every surviving
case. Check Region directly in Lean for exclusions. Python interval
generation is tested separately and is outside the trusted proof.

## Static corrections with a coded-cost bound

The opt-in envelope search considers a frozen forecast and a signed correction
table. A key is the low log2(n) bits of the previous outcome history XOR
(p >> 11). The history starts at zero and includes implied outcomes. Here p
is the 15-bit probability index. At each key the same weight in [-8,7] is
used at every occurrence. The correction is

    p + weight * grid * (min(p,32767-p) >> 7)

The grid is 1, 4 or 16 and n is a power of two from 1 through 131072. No
clipping is needed. A low confidence magnitude below 128 freezes the
correction. The teacher's update still sees its original forecast. These
conditions matter. A feedback loop into the teacher, a learned key, or a
new code for weights changes the optimization problem.

### Reproduce

Use the private four-byte forecast records from the suffix two-strong
or followers large build. The command checks the trace digest before
interpreting any file offsets. Run from the repository root with GCC 14,
Python 3.12 and Lean 4.19. Each run needs a fresh output directory.

    python3 -m optimization.x86 quant-envelope OUT FORECAST --lean lean
    python3 -m optimization.x86 quant-envelope CHECK FORECAST --audit --fixed SEED CALGARY

SEED is the matching pinned standalone executable. CALGARY holds the 14
original files. The second command builds and runs a local executable.
Keep these inputs and all generated binaries private. The audit replays
one minimizing table for each relaxed charge vector through the existing
32-bit coder and reader. It costs considerably more than screening.

The default target is 569632 bytes. With no packed-reader information,
the lower charge for that component is zero. The fixed 61369 bytes still
include the 42267-byte geo component and 19102 net bytes for the other
streams and loader accounting under the existing linker identity. The
reported maximum packed bytes also have to pay for any new header or
metadata. Override --packed-floor only with a justified lower bound on
these additional bytes. An observed price from another build is unsafe.
Jobs are conservative. An open job is not a predicted improvement.

### Why the bound survives arithmetic coding

For observed-bit numerator b in [1,65535], inclusive normalized width W
is at least 2^30. Either side of the integer split has width at most

    W * (16384*b + 1) / 2^30.

The extra unit covers rounding. The cost table rounds down the base-two
log of the reciprocal using 24 binary digits and a 60-bit mantissa.
Multiplying these inequalities telescopes over normalization shifts.
Every shift costs a bit, possibly deferred. Two termination bits pay for
the final interval being up to four times narrower than the initial one.
Thus the sum of charges divided by 2^24 is a lower bound in bits for this
specific stream format. This does not presume that ideal log loss is a
lower bound on arbitrary encoded messages.

### How the derivative enters

One pass per grid accumulates the 16 possible charges at each finest key.
Merging sibling keys exactly handles the smaller nested widths. At key i,
let g_i be the zero-weight charge minus the least charge. For k nonzero
weights, any slope t gives the upper bound on recoverable charge

    k*t + sum_i max(0, g_i-t).

The sorted gains are the discrete marginal savings. Taking t at a
breakpoint makes the bound tight for the relaxation. This is a derivative
of the relaxed optimum with respect to support size. The inequality holds
even if the original coded length is discontinuous. No assumption about
the training algorithm or convergence is needed.

For positions and values jointly ranked at fixed k, at least
ceil(log2(C(n,k)*15^k)) bits are needed by a fixed-width rank. A band
ending at h with h*2^d <= n therefore pays at least (d+3.75)k bits.
The position count follows by choosing one position from each of k
disjoint blocks. The value count uses 15^4 >= 2^15. Apply the slope
inequality at the worse endpoint of each band. The finer search also
tracks the leading 64 bits of the rank count with downward rounding.
Payload and table are byte aligned separately. The rank relaxation grants
the support size and layout for free. A variable-length prior favoring
one particular table is outside this rank argument.

### Physical layout and proof boundary

The fixed reader uses one packed prefix per teacher. The first 4800 geo
bytes are part of the packer input. Later bytes contain the remainder of
geo, a ten-byte little-endian header, the table, main stream and unchanged
side streams. The header stores main length, entry count or dense sentinel,
width exponent and grid. Dense entries cost four bits each. Sparse entries
cost 24 bits each including the address. Both layouts dominate the band
price. The inner packet reserves 1 MiB of address space. The outer segment
retains its memory size while its file size ends at the actual tail minus
the four terminal zeros. The loader hands the zero-filled region to the
inner executable. The original loader costs 18 more bytes than the compact
variant, charged in the reported packed price. This keeps the packed
prefix independent of table weights and payload length.

Envelope.lean proves the split, rounded logarithm witnesses, transcript
bound, support inequality, rank and storage bounds, interval exclusions
and portfolio minimum theorem. Generated certificates check coverage and
endpoint inequalities. The sharper per-count Python filter is tested
separately. The portfolio proof does not depend on its extra exclusions.

The connection to real files still trusts trace extraction, C++ charge
aggregation, per-key minima and excess sums, the compiler, packed sizes
and reconstruction receipts. Lean does not execute the ELF or reconstruct
the 18 million records from source. The fixed minimum applies only to
the stated layout and correction family with the supplied facts. It says
nothing about arbitrary x86 programs, other architectures or a different
serialization of the same function.

### Calgary results

The two committed reports use full pinned traces and a 569632-byte target.
The upper half of the following table grants the packed reader and header
for free. A support size is the number of nonzero entries, not a count
of weight vectors or a fraction of the cost of training a neural network.

| Quantity | Suffix two-strong | Followers large |
| --- | ---: | ---: |
| Ranked support sizes excluded / 786429 | 519252 | 482778 |
| Dense widths excluded / 54 | 9 | 7 |
| Original main stream bytes | 495559 | 493831 |
| Physical packed bytes including loader delta | 13482 | 14646 |
| Header bytes | 10 | 10 |
| Fixed-reader lower bound in bytes | 570420 | 569856 |
| Original executable bytes | 570198 | 569632 |
| Fixed-reader designs beating original / 108 | 0 | 0 |
| Exact arithmetic stream replays | 54 | 54 |
| Lower bound attained on replay | 50 | 48 |
| Lower bound one byte below replay | 4 | 6 |

The physical certificate uses the maximum per-cell saving and sum of all
cell savings, independently of hypothetical rank coding. Neither teacher
can repay a fixed 24-bit sparse entry or the full dense table. Including
the unchanged original in each menu leaves it as a minimum. The two
originals have existing native receipts in the followers directory.
Both new fixed readers passed the inner-image handoff check for zero,
dense and sparse tables. The larger new reader and the two inline variants
were priced and checked at handoff only.

**Rank refinement.** On followers large, seven of 513 bands initially
failed the no-gain inequality. Splitting them into 11 point cases, using
the exact rank price, and rounding both components to bytes left one
possible single-key win if the packed decoder stayed the same. Screening
all nonzero weights at all keys produced one necessary arithmetic replay.
Grid 16, width 4096, index 3808 and weight -3 reduced the main stream
from 493831 to 493829 bytes. The two-byte rank used up the saving.
Granting the layout and support count for free still left no strict win.
Rank results assume the measured per-key facts and complete survivor
replay. The physical minimum proof does not require this assumption about
the exceptional replay.

**Inline refinement.** A separately linked branch embedded the correction
in instructions, with no separate rank. The better layout increased the
packed price from 14432 to 14463 bytes, totaling 569661. The other totaled
569689. This tests only those two builds. A smaller instruction sequence
or a different layout remains open.

    python3 -m research.shortest_x86.quant.inline NEW_DIR SEED OUT
    python3 -m research.shortest_x86.quant.evidence suffix-envelope.json followers-envelope.json

The inline command uses the followers large envelope run containing one
survivor. The evidence command regenerates the Lean portfolio checks
without needing the private traces. To regenerate forecasts, use
suffix.screen.compile_model with followers.models.generate, the teacher
name and the pinned signals file. Run the resulting probe on all 18022496
decisions. Regeneration took 424.06 s wall for followers large. Screen
costs including compilation were 13.09 s and 26.74 s wall, respectively.
Separate audit passes took 83.47 s and 55.45 s. The single-key recheck
took 11.45 s and the inline builds together took 22.08 s. Audit and scan
timings come from separate executions with matching charges. These
in-sample timings include machine contention. The JSON records give
parent, child user and child system seconds separately.

### Reconstruction modes

Adding `--trace-replay` to `--fixed SEED CALGARY` uses the recorded
teacher probabilities and the generated fixed reader. The test still
performs the table lookup, arithmetic decoding, implied-bit checks,
inverse transforms, geo and raster decoding, and compares the final
concatenation to all 14 originals. Every decision is checked against the
cached outcome and file number. This mode embeds private trace data in
a test build. Never use its file size as an archive measurement.

The unassisted 570420-byte control was killed by signal 9 after about
27 minutes with no verified result. Its exact CPU time and the cause of
the kill are unknown. The trace-assisted run reproduced all 3141622 bytes
in 453.70 s wall. The larger teacher's newly linked control did not run
unassisted. The prior standalone receipts are for the original executables.

For followers large, trace-assisted reconstruction passed for the control,
the dense spelling of the single correction and the sparse spelling.
These took 328.35, 189.27 and 223.19 s wall respectively. Every output
matched the same 14-file digest. The separately linked inline builds
were checked at loader handoff, without claiming a native output replay.
