# Guild recipe proofs for MinArc

These are mathematical specifications for the 8 KiB Guild experiments.
The optimizer uses these rules without an Atlas database or an external
Guild installation. Run from the MinArc root with Python 3.10+ and Lean 4.19.

```sh
bash optimization/check_guild.sh
python3 -m unittest optimization.test_guild_proofs
bash optimization/check_guild.sh /path/to/discoveries.json
```

With a report, the checker strips identical ends of each verified route pair,
emits Lean claims for distinct recognized changes and checks them in a clean
temporary build. Row numbers start at zero. Unsupported rows are reported
and skipped. A failing claim exits nonzero. A successful build does not
authorize unsupported rows. To inspect the claims, run
`python3 -m optimization.guild_proofs /path/to/discoveries.json`.

## Encoding and compatibility

Use `python3 minarc.py compress input archive --guild` after
`bash core/build.sh`. The default command is unchanged. General compares
the fully priced incumbent with a fixed menu including plain zlib. The
optimizer moves byte maps through plane gathers, reduces the plane count
modulo 13, cancels inverse pairs, contracts Gray and fold sequences and
substitutes proved point predictors. It never commutes a history operation
through a shuffle. It runs each distinct normalized program once and
decodes any winning packet before writing. The encoder reports the total
member bytes saved by the optional menu as `guild_saved`.

A winning Guild member uses revision MNAB, which inherits MNAA. Its body
is tag 0x01, a one-byte instruction count (0–12), that many ASCII operations
in forward execution order and a single zlib stream. Full 8192-byte blocks
reset independently, and a short tail passes through unchanged before zlib.
Decoding bounds inflation to the declared length, rejects trailing data,
and applies the inverses in reverse order. A legacy decoder needs an
upgrade for MNAB. Existing V programs retain their 4096-byte page format.

| Instructions | Meaning |
|---|---|
| 2, 4, 8 | Gather residue classes in ascending order |
| g, G, f, F | Gray, inverse Gray, fold-two, inverse fold-two |
| d, s, x | Delta at lag one, delta at lag four, XOR at lag one |
| b, p | Subtract the two-stage constant predictor or subtract one |
| c, t | Subtract the low-bit quotient or the equivalent indicator of one at lag 256 |
| h, q | Subtract the four-operation predictor or its sparse equivalent at lag 256 |

`GuildOptimization.lean` proves the packet and archive cost inequalities
for a retained incumbent with equal framing. The Python optimizer is tested
against the specified operations. It is not extracted from Lean.
The archive codec excludes numerical fitting, Astrolabe table generation,
Zstandard and DCP. [Standalone executables](SFX.md#numerical-inference)
also compete with a fitted two-tap numerical reader.

## Which results transfer

| Module | What is proved | Scope |
|---|---|---|
| GuildPlanes | Plane shuffles gather the same indices when their bit counts agree modulo 13. The inverse undoes the route. | Exactly 8192 bytes at the change site. Only independent byte maps commute with the gather by this rule. |
| GuildBytes | Gray, fold, rotation, pair swaps, half turns, zigzag, table fusion and cancellations. | Eight-bit arithmetic. Includes the V1 opcode 11 bridge. |
| GuildHistory | Causal table recovery, motion over deltas, stride four, block residuals and XOR with the V1 opcode 15 decoder. | Motion requires inverse tables for every prior delta. |
| GuildTables | A two-stage octave predictor is constant. Two class predictors agree under the stated class semantics. A four-operation predictor reduces to one conditional. | Previous-block input, zero initialization and the specified integer operations. |
| GuildPredictive | Exact modular word recovery under a deterministic predictor, including two-tap Q28 refits. | Refit requires new errors. Reusing existing errors requires agreement of the predictors. |
| GuildRecipes | Reversible composition for the nine transform-based leaderboard paths. Two pairs share an identical front end. | Terminal implementations and motion are parameters with recovery obligations. The numerical entry is modeled separately by GuildPredictive. |

The checker trusts the mapping from Guild names to the documented operations.
Confirm the registry and intermediate width before using a rule. The plane
equivalence holds for any array of that width, including the output of a
shared length-preserving prefix. The pointwise rule quantifies over one
identical byte map on both sides. It gives no permission to move a
history-dependent predictor through a shuffle. An arbitrary shared suffix
preserves equality. Repricing must include selector, tables and decoder cost.

## Discovery extension

[GuildDiscovery.lean](GuildDiscovery.lean) proves aligned endpoint coverage,
nested price selection, composition through a shared suffix, Gray fusion,
one-tap equivalence for invertible maps, causal state agreement, confidence
scaling and cost updates. The models assume the indicated arithmetic and
equal causal state. They do not verify C++ floating-point generation.
The expanded archive search appends normalized combinations of gathers with
deltas, XOR, Gray and fold. The tables below describe the original menu.
The ordinary SFX search uses distributed nominations and full reader pricing.

## Findings from two local snapshots

The snapshots end at seeds 4,525,976 and 4,533,601. Each contains 128 replay
observations. Of 26 distinct changed route pairs, 24 have a modeled identity.
They cover 244 plane-only cases, five pointwise commutations, three fold or
Gray changes and two predictor changes. These counts describe 254 observations,
not 254 independent theorems. No compression ratio follows from the counts.

* The six-node predictor applies signed magnitude twice and the integer
  octave once, then repeats that stage. Its prediction is 1 for all 256
  byte values. The observed replacement saved 4,226 route-description bytes.
* With just one magnitude and one octave, byte 127 instead predicts 15.
  On a constant 127 window the 3 by 3 and 6 by 6 versions diverge from
  predecessor at offsets 9 and 36. Neither is admitted.
* For the third-ranked recipe, a 256-byte-lag predictor returns 7 when the
  previous byte at that lag is 15, and 15 otherwise. This gives the same
  residuals as the entire nibble-difference, choose-two, reflect and saturate
  chain. The substitution preserves the stream. Its runtime still needs timing.
* The quotient and common-class equivalence assumes common labels computed
  on the full byte domain with the first two classes distinct and canonically
  numbered. It cannot be inferred from a partial training alphabet.

Independent local checks compared all 26 changed pairs on seven constructed
windows and tested all 65,536 motion table entries. Those checks support
the correspondence with the implementation. Lean checks the models and
does not verify the Python implementation, external entropy codecs, packet
framing, or complete executable recovery.

## Archive measurements

Run `python3 research/bench_guild.py` from the repository root after building.
The [measurement log](../evidence/guild.jsonl) starts with the host, toolchain,
OpenMP thread count and chunk size. Every subsequent row records SHA-256 and
two arrays. Each array gives output bytes, process CPU seconds, wall seconds
and peak process KiB for that invocation. Each archive was decoded with the
ordinary CLI and the result compared byte for byte with its source.

The recipe menu came from prior Guild observations. The five general inputs
below were evaluation cases. The last two were constructed to exercise
specific patterns. None were used to fit models or tune thresholds.
The columns compare General, General plus a plain zlib candidate, General
plus the original menu and General plus the optimized menu. All numbers
include the 48-byte archive header, 40-byte member frame and every program
byte. The shared reader is excluded, as for other General members. The new
codec module is 4,043 bytes of Python source including encoder functions.
It imports standard zlib and existing MinArc transforms.

| Input | General | Add zlib | Original menu | Rewritten menu |
|---|---:|---:|---:|---:|
| Lean source | 4,593 | 4,593 | 4,593 | 4,593 |
| Binary | 6,243 | 6,243 | 6,243 | 6,243 |
| Mixed | 16,610 | 16,610 | 16,610 | 16,610 |
| Repetition | 121 | 121 | 121 | 121 |
| Noise | 16,473 | 16,473 | 16,473 | 16,473 |
| Interleaved periodic columns | 7,302 | 7,302 | 562 | 560 |
| Float32 sine waves | 11,251 | 11,251 | 9,416 | 9,416 |
| Total | 62,593 | 62,593 | 54,018 | 54,016 |

The five general cases retained the incumbent. The two diagnostic cases
account for the entire reduction. Adding the recipes saved 8,575 bytes.
Shortening three two-way gathers to a single eight-way gather saved another
two bytes in the program header. Equivalent payloads have identical zlib
sizes. This mix does not estimate a general compression rate. In this single
run total encode CPU was 4.08 s for General and 4.09 s with Guild enabled.
The timing differences are too small to infer a speedup.
