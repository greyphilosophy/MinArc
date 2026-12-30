# Reversible region programs in General

`--expand PLAN.json` is an optional final search for any nonempty input
that fits one chunk (default 8 MiB, maximum 64 MiB). It compares the
ordinary archive, including other requested options, with complete native
fits of the transformed input. A tie retains the original bytes. A strict
win uses MNX1. Recovery needs the decoder and the archive alone.

## Example

For a 512-byte file, try swapping two regions, reversing 16-byte rows in
the first region, and predicting four-byte samples in the second.

```json
{
  "lengths": [320,192],
  "plans": [
    {
      "order": [1,0],
      "trees": [
        ["choice",["id"],["rows",16]],
        ["choice",["id"],["then",["numeric",1],["lanes",4]]]
      ]
    }
  ]
}
```

```sh
python3 minarc.py compress input archive --bank --sets --expand plan.json -j 1
python3 minarc.py decompress archive recovered -j 1
cmp input recovered
```

Lengths and trees are indexed in original order. Each traversal lists
all region indices exactly once. A length must be positive and the sum
must match the file. These boundaries and the proposed operations are
encoder inputs. They can originate from a format parser or an external
search. The compressor does not infer arbitrary boundaries automatically.

## Five extensions

1. **Noncausal traversal.** Reverse bytes, reverse complete rows while
   preserving within-row order, or gather fixed-width sample lanes. The
   two latter operations require a width dividing the region length.
2. **Arbitrary permutations.** Gather up to 256 variable-length regions.
   The inverse reads the transmitted order, decodes each region using
   its own program and scatters the result into original order.
3. **Specialized predictors.** The spatial residual XORs a byte with a
   bitwise majority of west, north and complemented northwest. The first
   row is retained. The numeric transform recognizes a subset of normalized
   big-endian sign/magnitude base-16 samples. It ranks the magnitudes in
   seven exponent bands and predicts the signed rank from the previous
   rank or a clipped linear extrapolation. A zigzag residual occupies a
   disjoint tag range. Each eligible sample is exchanged with its tag.
   Literal words that happen to be tags undergo the inverse exchange.
   Other values and trailing partial words survive intact. Both sides
   update history from the original word. No floating point is used.
4. **Recursive generation.** Nest `then`, `split`, `repeat` and `choice`.
   The generator expands alternatives by Cartesian product. It deduplicates
   identical wire programs. Each region permits at most 12 levels and
   64 executed primitive leaves, with at most 64 generated plans before
   deduplication. These are explicit search and resource limits.
5. **Joint selection.** For each layout fit OCM4, OC5A and OCSW, comparing
   their original and eligible set-coded guidance. Count the whole program
   including reconstruction information before choosing a winner. Only
   the winning packet is transmitted. This is a minimum within the offered
   menu under installed-decoder byte pricing. Decoder distribution and CPU
   are measured separately. There is no claim of unrestricted optimality.

## Wire format

The ordinary 48-byte header and single 40-byte frame surround an X member.
The tag and one byte for region count minus one precede a little-endian
32-bit length per region and one traversal index per region. Each program
uses prefix order. The remaining bytes are a complete native outcome or
an S wrapper in native mode. The stream and frame hashes cover the original
input and stored member respectively.

| Opcode | Operation | Following fields |
|---|---|---|
| 0 | id | None |
| 1 | reverse | None |
| 2 | rows | Width, u16 |
| 3 | spatial | Width, u16 |
| 4 | numeric | Order 1 or 2, u16 |
| 5 | lanes | Width, u16 |
| 6 | then | Two programs |
| 7 | split | Cut, u32 and two programs |
| 8 | repeat | Count, u32 and one program |

Choice nodes disappear before writing the archive. Widths, cuts and counts
are positive. Cuts are strictly inside their parent region.

## Scope of the proofs

[Expansion.lean](Expansion.lean) proves row reversal, indexed scatter after
gather, synchronized state updates, XOR inversion and the numeric swap
on an abstract sample/tag domain. It proves inverse and length obligations
for recursively composed codecs, coverage of a binary product, two-stage
selection and non-regression for a valid incumbent. [Examples](ExpansionTests.lean)
check the measured menu arithmetic. The Lean results assume a correct
word-to-symbol mapping, valid primitives and correct cost inputs. The
Python wire parser, concrete numeric mapping and native arithmetic codec
are tested separately. The tests enumerate both signs of every recognized
magnitude, include tag collisions, malformed trees and truncation, and
exercise recovery after deleting the plan.

## Full Calgary comparison

Use Python 3.11+, a C++17 toolchain with OpenMP and zlib, Lean 4.19.0,
ZPAQ 7.15 and the 14 lowercase originals in research/calgary.sha256.
The source package control reads the parent implementation at e86bcc5
from Git history. Run from a full checkout.

```sh
bash core/build.sh
bash proofs/check-v1.sh
python3 selftest.py
python3 research/expansion_benchmark.py originals new-work /path/to/zpaq
```

The runner evaluates one layout at a time to keep memory bounded. It saves
the search input as new-work/plan.json. To run the regular encoder on the
same sorted stream and compare its result to the staged selection, use

```sh
python3 minarc.py compress new-work/input direct.min -j 1 --bank --sets --expand new-work/plan.json
cmp direct.min new-work/trial
```

The [receipt](../evidence/expansion.json) contains the plan, native sizes
before and after guidance coding, SHA-256 values and CPU measurements.
Only the benchmark knows Calgary filenames and constructs its plan.
Its orders and dimensions are informed by earlier Calgary studies.
These results are in-sample. Each candidate transmits all region lengths
and the entire permutation even though the MFD1 table also carries file
lengths in alphabetical order.

| Layout | Program bytes | Folder bytes | Encode CPU s | Replay CPU s |
|---|---:|---:|---:|---:|
| Control with bank and sets | 0 | 623,291 | 273.27 | See package |
| O, reference order | 86 | 620,433 | 124.73 | 149.94 |
| OR, O plus reversed 216-byte rows on pic | 88 | 620,197 | 115.45 | 113.98 |
| N, OR plus first-order numeric and lanes on geo | 100 | 618,351 | 132.68 | 141.72 |
| N2, second order instead of first | 100 | 618,003 | 128.88 | 135.23 |
| S, OR plus spatial on pic | 92 | 643,678 | 119.88 | 200.55 |
| NS, first-order numeric plus spatial | 104 | 641,889 | 92.05 | 119.92 |

The numeric tree leaves the first 200 bytes of geo intact, predicts the
remaining complete four-byte words and transposes their four byte lanes.
The second-order template saves 2,194 bytes relative to OR. It saves
348 bytes relative to first order. Adding spatial prediction to OR costs
23,481 bytes. These comparisons include program fees. The selected OCSW
packet originally cost 617,701 bytes. Set coding saves 29. Add 100
program bytes, 40 frame bytes, 48 header bytes and the 143-byte MFD1
directory to obtain 618,003. All six selected per-layout members
recovered the full 3,141,622-byte input, byte for byte.

The control and the six encoder fits ran as independent processes. The
same selection routine as the CLI consumed their exact serialized packets.
The 986.98 CPU seconds are the sum of control, six fits including inverse
transform checks, and assembly. This is measured work across staged jobs,
not elapsed time for a serial CLI invocation. Replay, source packaging,
compilation and external verification are separate. Resource pressure
interrupted some verification jobs. The receipt counts successful runs
and excludes abandoned attempts. Timing differences from concurrent jobs
should not be read as intrinsic decoder speed differences.

### Distribution cost

For each side we stored the MFD1 archive, source needed for this decoder
path, license, unpack script and C++ build command in ZPAQ 7.15 method
50 with one thread. The packaged source uses the same General decoder
modules as the checkout on each side. The baseline uses e86bcc5. Both
copies of the folder harness pass CLI timing output through to the audit.
Python, Linux, ZPAQ, a C++17 compiler, OpenMP and zlib are assumed
installed. The experiment excludes unused executables, the original data,
the encoder search plan and the Lean toolchain from transmission. The
package includes every dependency needed for its own tested archive under
these assumptions. Each side extracts, recompiles and restores in a new
directory. The audit compares every filename and byte against the 14
originals and checks the published corpus hashes.

The net size above the MFD1 archive includes the effect of outer compression.
It is not a standalone source size. Packages can vary with timestamps.
These are matched General source packages. The older hand-trimmed OCSW
and Five research readers have different packaging costs.

| Matched measurement | Control | Expansion |
|---|---:|---:|
| Archive bytes | 623,291 | 618,003 |
| Net package overhead | 27,423 | 29,751 |
| ZPAQ bytes | 650,714 | 647,754 |
| Encoding CPU s | 273.27 | 986.98 |
| Packaging CPU s | 5.03 | 7.04 |
| Installed decoding CPU s | 104.40 | 159.91 |
| Extraction CPU s | 5.36 | 6.36 |
| Compilation and recovery CPU s, including decoding | 113.17 | 170.94 |
| Exact files | 14/14 | 14/14 |

The 5,288-byte archive saving falls to 2,960 bytes when distributing
the decoder. Including package creation costs 278.31 and 994.02 CPU
seconds respectively. Extracting, compiling and recovering costs 118.53
and 177.30 CPU seconds. Do not add installed decoding again.
