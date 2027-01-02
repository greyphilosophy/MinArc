# Gated prediction and the twelve-forecast bound

[ChampionGates.lean](ChampionGates.lean) extends [Twelve.lean](Twelve.lean).
The [Calgary board](https://mattmahoney.net/dc/calgary.html) records
[Kamila Szewczyk's 511,909-byte entry](https://mattmahoney.net/dc/calgary-511909.zpaq)
and [Nunziante Immediata's 507,906-byte entry](https://mattmahoney.net/dc/calgary-507906-r.zpaq).
The submitted code is in `c.C` and embedded in `r`, respectively.
The archives have SHA-256 digests
`341b193bb986db06e0fdd78001362c09d5511cc7a1aee378f8907e9d937c7b02`
and `8cb9b1a017ee63c2793ff43844c0cf35a8efac26d1118555afea97c4c539e273`.

## Scope

Both Wj implementations use a 512-to-1536 recurrent map per head, grouped
as candidate, retention and output. The model uses scaled integers. The
activation callback supplies clamped values after any gate bias and input
scaling. The blend result is a numerator with denominator 2s. The caller
must rescale it before the next step. The hull proof assumes the activation
bounds. It does not prove rounding behavior, the activation approximation
or equivalence to either C++ program. Matrix inclusion concerns coefficients
only. The algebraic 3/4 blend does not reproduce the entire MinArc update.

The stride and window definitions follow the text schedule in Wj::J.
Both sources select the same auxiliary mode for each of the four Ya seeds.
The abstract learner permits a delayed label computed from bytes already
decoded, newest first. Its state can include pending examples, weights and
optimizer state. Prefix causality and synchronized recovery require an
identical deterministic learner, initial state and inverse coding operations.
These proofs do not verify the actual gradient loops or range coder.

## Comparing Andrew Epstein’s 529,104-byte decoder

Epstein uses [four networks and the same seeds](https://github.com/Eppie/calgary-corpus-challenge/blob/640505db0003a1e0ba8d91b3be26e9c48e63cb91/codec.hpp#L770-L773).
His [cell update](https://github.com/Eppie/calgary-corpus-challenge/blob/640505db0003a1e0ba8d91b3be26e9c48e63cb91/codec.hpp#L395-L428) also shares the candidate, coupled
forget/input gate and output gate. The initial forget bias varies by lane
as `3j/511 − 0.5` in Epstein and `2j/511 − 0.4` in the other two entries.
The model leaves this bias inside the activation callback.

| Text path | Epstein | Szewczyk and Immediata |
|---|---:|---:|
| Initial window / stride | 12 / 4 | 12 / 4 |
| Mature window / stride | 48 / 16 | 40 / 20 |
| Word slots | 32,768 | 22,000 |
| Word projection width | 48 | 80 |

The [training loop](https://github.com/Eppie/calgary-corpus-challenge/blob/640505db0003a1e0ba8d91b3be26e9c48e63cb91/codec.hpp#L442-L484) advances the text schedule by the
previous stride. At 40,000 or more credited bytes, `matureSchedules`
proves the two steady schedules above. The [word dimensions](https://github.com/Eppie/calgary-corpus-challenge/blob/640505db0003a1e0ba8d91b3be26e9c48e63cb91/codec.hpp#L523-L534)
come from source inspection. The auxiliary-mode comparison in Lean covers
only Szewczyk and Immediata. These differences alone cannot explain archive sizes.

## Applying the bound

Measure a proposed new forecast on exactly the same events as the twelve
cached models. At each coded event subtract its Q24 charge from the best
old charge, clamp negative differences to zero and sum. This gives the
maximum gain from adding the forecast to the hindsight menu. For multiple
new forecasts use their eventwise minimum first. Do not sum overlapping gains.
One byte equals 134217728 Q24 units.

For packed reader lower bound R and the unchanged 61,369 fixed bytes, the
following are necessary to strictly beat the indicated hypothetical ELF budgets.

| Target | Maximum main at R = 0 | Minimum gain in Q24 units |
|---|---:|---:|
| 511,909 | 450,539 | 2,076,699,793,626 + 134,217,728 R |
| 507,906 | 446,536 | 2,613,973,358,810 + 134,217,728 R |

Use R = 0 absent a proven stronger bound. A measured reader size from another
architecture is not a valid lower bound. Theorems reject511 and reject507
assume the pinned old Q24 receipt and the expanded arithmetic envelope.
They do not apply unchanged to another transform, file order, fixed-cost
partition or coding model. The champion archives permit installed tools
while the MinArc reference is an isolated ELF. Neither target is assumed optimal.

## Verification

From this directory with Lean 4.19.0 run the following in Bash.

```bash
set -eu
build=$(mktemp -d)
export LEAN_PATH="$build"
lean -DwarningAsError=true -o "$build/Twelve.olean" Twelve.lean
lean -DwarningAsError=true -o "$build/ChampionGates.olean" ChampionGates.lean
lean -DwarningAsError=true ChampionGatesTests.lean
```
