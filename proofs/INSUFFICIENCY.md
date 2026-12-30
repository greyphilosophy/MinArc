# Which restrictions cost bytes?

The [Lean statements](Insufficiency.lean) distinguish a missing operation
from a missed search result. A strict improvement over a finite menu
refutes that menu's sufficiency. To lift this result to a language one
must show that every valid old description costs at least one of the
control prices. The theorem `separation` requires that hypothesis.
[Examples](InsufficiencyTests.lean) check the measured inequalities and
reuse the guidance partition proof. Native decoder execution, file
comparisons and measured sizes are external evidence.

## External counterexample

Kamila Szewczyk's [511,909-byte submission](https://mattmahoney.net/dc/calgary.html)
is the pinned external witness. The CLI checks its length and SHA-256.
It never runs code from the submission. The check is deliberately limited
to identity. The theorem `external` requires successful reconstruction
under the same portable accounting rules. See the separate
[replay workflow](https://github.com/greyphilosophy/MinArc/actions/runs/52623033930)
and [prior controls](WITNESS.md). The previous portable OCSW, reordered
OCSW and Five packages cost 634,064, 631,032 and 630,769 bytes.
The external price beats the best of these three by 118,860 bytes.
This comparison alone cannot assign a cause to the difference.

One limitation is unconditional arithmetic. The prior MNS1 solution
retains 622,988 native bytes outside its guidance packet. Even free guidance,
framing, directory and reader leave 111,079 bytes above 511,909. These
fixed bytes include 25 header bytes. The suffix after those fields alone
is 622,963 bytes. A competitive solution must change how that suffix is
produced or represented.

## Full Calgary experiment

[Recorded results](../evidence/insufficiency.json) use the existing
OCSW encoder with the same native options for all runs. The reference
reader processes pic in reverse row order, leaving bytes within each
216-byte row in order. We tested that operation separately from its
file order. We did not transplant the reference pixel model.

| INS1 control | Native bytes | Overhead | Total |
|---|---:|---:|---:|
| A, alphabetical | 623,084 | 232 | 623,316 |
| R, alphabetical with reverse rows | 622,701 | 235 | 622,936 |
| O, reference order | 620,144 | 232 | 620,376 |
| OR, both | 619,905 | 235 | 620,140 |
| Cold, one stream per file | 639,253 | 752 | 640,005 |

INS1 is an audit envelope. It charges 143 bytes for the ordered directory
and CRC, 48 for the header, one mode byte and 40 per frame. A reversed
region adds a file index and a two-byte row width. The order travels in
the directory. This control omits the optional Y and S repacking stages
to isolate the impact on the native coder. CPU fields measure the native
subprocesses for the four joint runs, excluding packaging and the Python
audit. They ran concurrently and are single observations. The independent
file runs were not separately timed.

### Five tests

1. **Primitive.** A fixed forward program from TransformBytes preserves
   equal input prefixes. The first byte of the last row can distinguish
   two inputs with identical initial rows. Lean checks the two-row
   counterexample. Reversing whole rows needs access beyond this causal
   instruction set. It saved 380 bytes in A versus R. An input-dependent
   choice of program or a different coder lies outside the impossibility proof.
2. **Composition.** OR beat the best of A, R and O by 236 bytes. After
   ordering, reversing rows is worth 144 bytes less than in alphabetical
   order. The gains cannot simply be added.
3. **Recursion.** For the actual 96 guidance bytes of A, the cheapest
   of nine legal one-split partitions costs 73 bytes. A nested split
   with cuts at 60 and 68 costs 72 including tag and flags. The existing
   set optimizer already finds this path. This tests binary refinement
   depth, not arbitrary recursive program generation.
4. **Shared knowledge.** A single stream beats 14 independent streams
   by 16,689 bytes. Exactly 520 come from fewer outer frames. The remaining
   16,169 include native headers, terminations, changed fits and predictor
   state. The comparison cannot isolate learning alone. General can already
   preserve state in the joint stream.
5. **Description.** The same three records fit in 542 bits plus a two-byte
   tag and flags, or 70 stored bytes including padding. A six-bit length
   minus one and seven-bit descriptor precede each record. Each explicit
   count uses the bit length of the number of digits and each rank uses
   the bit length of cardinality minus one. Expanding the compact bytes
   recovers the complete previous 72-byte packet, then the original
   OCSW bytes. This is a strict two-byte improvement under installed
   reader accounting, with no claim of a minimal bit encoding.

Only the first two comparisons test the new traversal. The last three
use different controls. Adding their savings would double-count existing
capabilities. The audit makes no change to default compression or archive
compatibility. INS1 and compact J packets are research representations.

## Reproduce

Use a built General checkout with Python 3.11+, Lean 4.19.0 and the
14 lowercase inputs listed in research/calgary.sha256. The audit needs
a local copy of the pinned challenge archive. The optional --keep path
must be new and retains originals, decoded copies and the three native
outputs per run. All controls decode and compare their complete inputs.
Each traversal is inverted and checked against all original names and bytes.

```sh
bash core/build.sh
bash proofs/check-v1.sh
python3 selftest.py
OMP_NUM_THREADS=1 python3 minarc.py insufficiency originals champ.zpaq --keep work > audit.json
python3 research/insufficiency_package.py originals work O /path/to/zpaq portable-O
python3 research/insufficiency_package.py originals work OR /path/to/zpaq portable-OR
```

The optional package commands require ZPAQ 7.15, a C++17 compiler and a
trusted local checkout. They generate a common single-member reader,
compress the data, source and build script with method 50, extract them,
check the three files, compile and replay. Package hashes can vary with
timestamps. The reader checks the directory and native CRCs. The final
file-by-file verification is independent.

The measured O and OR packages use identical 29,353-byte reader sources
and 41-byte scripts. Both rebuilt from the extracted ZPAQ and restored
all 14 exact files. O costs 631,136 bytes. OR costs 630,995, saving 141
bytes after packaging. OR is still 226 bytes larger than the separate
Five profile and 119,086 above the challenge price. Its 141-byte margin
describes this particular pair of packages. The pre-existing O-only
reader in WITNESS.md had a smaller source and a 631,032-byte package.

The current implementation can already share state and refine the
guidance recursively. The profitable additions demonstrated here are a
noncausal layout operation combined with an order search and a compact
wire spelling. The next missing capability to investigate is joint
selection of specialized predictors and reversible preprocessing for
regions such as geo and pic. The champion's decoder uses a specialized
numeric reconstruction and pixel-specific state. These tests isolate
traversal, not the incremental contribution of those predictors.
