# Guild recipe proofs for MinArc

These are mathematical specifications for the 8 KiB Guild experiments.
They are independent of any Atlas reader. They do not add opcodes or
install codecs. Run from the MinArc root with Python 3.10+ and Lean 4.19.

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
