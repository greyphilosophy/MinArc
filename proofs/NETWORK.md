# What architectures can MinArc describe?

This reference language treats hidden structure, shared features, trainable
parameters, learning rules and graph edits as part of the description.
The decoder is shared. All costs below are **bits**. No result here prices
an x86-64 executable or identifies the best network for Calgary.

## Coverage

| Module | What Lean checks |
| --- | --- |
| Network | Ordered integer graphs of arbitrary finite width and depth, head banks, signed gradient updates and a finite-state compiler |
| NetworkCode | Prefix-free network syntax, round trip and exact enumeration by bit length |
| NetworkGrowth | Decoder-visible growth, replacement and graph rollback, including a plan whose width has no fixed bound |
| NetworkCodec | Adaptive prediction, exact residual recovery and an incumbent-derived cutoff |
| NetworkFamilies | Shared histories and distinct head weights, clipped updates, a four-head width-512 shape and a strict separation from finite-state predictors |
| NetworkMachine | Compiling two-counter programs with conditional jumps, internal ticks and observation requests |
| NetworkUniversal | A shared reader for both modes and a minimum over every accepted packet |
| NetworkAttention | Hard attention with stable ties, dynamic dictionary lookup and isolated updates |
| NetworkTests | Concrete size, replay, malformed-input and timeout cases |

A state slot can hold a weight, history feature, optimizer accumulator or
address. Every hidden node can read prior nodes and incoming state. Head
expressions read the same feature bank. The mixer sees all heads. Update
expressions run simultaneously on the observed bit and the old features.
Unbounded signed integers avoid overflow in these semantics. Quantization,
clipping and wraparound must be modeled explicitly for a native target.

### What the coverage proofs mean

* For any finite deterministic bit predictor, number its states and give
  its score and both transitions. `finiteCoverage` compiles those functions
  to literal integer expressions and preserves all scores and final state.
  `planCoverage` also handles initialization from an empty decoder. This
  includes bounded-memory online learners in principle. The state table can
  be exponentially larger than an ordinary implementation.
* `beyondFinite` separates strict prefix majority with an unbounded counter
  from every fixed finite-state predictor. Two distinct positive counts
  can be distinguished by appending the smaller count of zeroes.
* `Micro.simulation` preserves the outputs, state and timeout of each
  two-counter program at every fuel budget. `Universal.executable` gives a
  decodable packet for any completed run from zero. This is a simulation
  theorem for the stated instruction set. No claim is made that arbitrary
  programs halt or that all real-valued neural computations are exact.
* The adaptive mode consumes one bit per step. A gate sees the decoded
  outcome and previous features before editing the graph. Substituting
  a new graph transfers memory by index. Undo restores topology only.
  The separate variable-time mode retains a fixed graph and charges its
  clock in the bitstream. Zero scores mean silent ticks only in this mode.

## Search and cost

`Universal.optimal` constructs a minimum under the specific total reader
`Universal.receive`. A valid incumbent bounds the length of any better
packet. Enumerating all strings up to that length includes every possible
competitor, even noncanonical packets. `Packet.allPlans` uses the same
logic for canonical adaptive plans. Neither proof requires solving the
halting problem. The exhaustive reference algorithms are exponential.

The residual format uses 00 for eight correct predictions, 1 followed by
a bit for a single residual, and 01 to terminate. In `NetworkTests` a
miss can install a new head, and a later error can undo it. On all-one
inputs the complete packets, including the mode bit, measure as follows.

| Input bits | Fixed zero predictor | Reactive plan |
| ---: | ---: | ---: |
| 8 | 36 | 98 |
| 128 | 276 | 128 |

These are comparisons between two witnesses. A match to the input length
does not establish compression or optimality. The four-head witness uses
a shared history and 2,048 learned coefficients. It makes no claim of
equivalence to a competition model or to its word predictor.

## Reproduce

Run from the repository root with Lean 4.19.0, in a clean checkout.

```sh
set -eu
build=$(mktemp -d)
mkdir -p "$build/proofs"
export LEAN_PATH="$build"
for module in Witness Regret Improve Network NetworkCode NetworkGrowth \
    NetworkCodec NetworkFamilies NetworkMachine NetworkAttention \
    NetworkUniversal NetworkTests
do
    lean -DwarningAsError=true -o "$build/proofs/$module.olean" "proofs/$module.lean"
done
```

The repository's standard axiom audit discovers these tracked modules.
No native evaluation exception is required.
