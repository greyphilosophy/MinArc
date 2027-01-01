# Simultaneous architecture expansion on Calgary obj2

The 569,139-byte inheritance winner is the control. The unchanged width-64
teacher predicts the entire corpus. An optional trainable residual network
is active only on the 246,814 obj2 bytes after the mode byte, in the last
neural file. It leaves the teacher's future forecasts unchanged, so the
private teacher trace can be reused. This measures expansion of a second
layer. No result here sets a bound on the best end-to-end network.

## Measured results

| ID | Variant | Main | Packed | ELF | Net saved |
|---:|---|---:|---:|---:|---:|
| -1 | Control | 493,002 | 14,768 | 569,139 | 0 |
| 15 | Four changes together | 493,027 | 15,191 | 569,587 | −448 |
| 31 | Four together at quarter rate | 492,827 | 15,184 | 569,380 | −241 |
| 18 | Smallest dense ELF | 492,824 | 15,028 | 569,221 | −82 |
| 22 | Shortest main stream | 492,816 | 15,155 | 569,340 | −201 |
| 34 | Best single aligned context | 492,870 | 14,916 | 569,155 | −16 |
| 38 | Five nested word prefixes | 492,821 | 14,928 | **569,118** | **21** |

All 46 ELF prices include the unchanged 37,467 geo remainder, 4,573
line-break bytes, 18,249 raster bytes and 1,080 fixed bytes. The packed
region includes the first 4,800 geo bytes. Each executable embeds the
selected variant, architecture constants and reader. There is no external
weight file, separate selector or free decoder. All weights are initialized
or learned at decode time. Columns, key 87 and compiler settings are fixed.

The [split ledger](../split/README.md) attributed 42,661 arithmetic bytes
to obj2 versus the forum's 33,555. The common prefix is unchanged, so
subtract the main-stream saving directly. Plan 38 spends 42,480 bytes,
closing 181 of the 9,106 payload bytes. Its 160 additional packed bytes
leave 21 net bytes (0.23% of that gap). The 9,085 cost-adjusted remainder
is a comparison charging all marginal code to obj2. The raw file gap is
8,925. Neither is a lower bound. This is an in-sample search.

## Factorial

Bits 0 through 3 independently enable width 512 instead of 64, a recurrent
link from the previous hidden state, content-based hard attention, and
16 specialist banks instead of one. Bit 4 scales all learning rates by 1/4.
All 16 subsets were tested at each rate. The output index includes the
bit's position within a 16-bit word and the teacher's favored bit. The
preceding aligned word indexes an embedding. Its high byte is used as a
context, without assuming an instruction boundary. The four attention keys
are the latest end-of-word states associated with high bytes that share
the same six upper bits. Selection maximizes the embedding dot product.
A missing key is a zero vector. Ties favor the first slot.

The update uses prediction error with a local activation derivative.
It does not backpropagate through time or differentiate the attention
selection. Weights, state and history are updated even on 8,064 implied
bits, which do not enter arithmetic coding. Execution uses deterministic
initial signs for output vectors, zero embeddings and no random seed file.

The fourth mixed finite difference was −17 bytes at full rate and −8 at
quarter rate. Only −2 and −3 bytes respectively came from the stream.
The rest came from changed packing. These differences measure departure
from additive prices, not a guaranteed gain over the control. At quarter
rate, averaged over the eight matched pairs per switch, widening cost
14.75 total bytes, recurrence saved 4.25, attention cost 116.5 and
specialization cost 30.75. Those numbers apply to this grid only.

Plans 32–36 isolate the sign/position/aligned high-byte bias, at rates
1/8 through 1/128. Plans 37–44 learn sums of sparse biases. The previous
16-bit word has a leading sentinel. The key loses four bits at a time
for plans 37–40 and eight for 41–44. Rates are 1/32 through 1/256 in
each group. Plan 38 uses five contexts (16, 12, 8, 4 and 0 prefix bits)
and rate 1/64. This simpler model omits the added dense layer.

## Evidence and reproduction

Use Linux x86-64 with GCC 14.2. ROOT is the private output of the
[inheritance experiment](../inheritance/README.md), including single_keep
and single_keep-keys. CAL is the 14-file manifest directory. WORK should
be new. Only execute trusted local inputs.

```bash
python3 -m optimization.x86 obj-expand
for plan in {-1..44}; do
  python3 -m optimization.x86 obj-expand build "$ROOT" "$WORK" "$plan"
done
for plan in 15 31 38; do
  python3 -m optimization.x86 obj-expand native "$CAL" "$WORK" "$plan"
done
```

The offline report verifies the Lean witness against factorial.json.
Simultaneous.lean covers the configuration space, routing bounds, dependence
on the two optional state inputs, abstract causal order, byte accounting and
the mixed difference. JointPrices.lean certifies the supplied finite prices.
The proofs do not verify compiled network semantics. All streams passed
independent U32 interval readback on the fixed trace, all loaders handed
off the exact inner images, and the control matched the original executable
hash. Only selected native replays verify full decoder synchronization.

The 46 final builds took 553.837 child CPU seconds in aggregate, including
recoding, interval checks, compilation, packing and loader checks.
Rebuilding plans 15, 31 and 38 took another 61.23 child CPU seconds and
matched the exact ELF hashes. Per-job wall seconds and peak child RSS
(KiB) are recorded separately under concurrent load. The array column is
logical float storage, excluding pointers and counters, before compiler
elimination. Plan 38 uses a 16 MiB table, plan 31 declares about 129.5 MiB.
Runtime memory is separate from archive length. The timers exclude original
teacher capture, exploratory work, Lean checks and separate native runs.
No corpus, private signals or executables are committed.

All three selected executables ran in empty directories with no external
input, an empty environment and no trace. Each returned zero with empty
stderr and exactly the 3,141,622 bytes of the 14 manifest originals.

| Plan | Wall seconds | CPU seconds | Peak RSS KiB |
|---:|---:|---:|---:|
| 15 | 4357.928 | 2682.118 | 824348 |
| 31 | 4285.405 | 2590.747 | 829340 |
| 38 | 4199.707 | 2599.623 | 804636 |

The runs overlapped under shared CPU load. These times do not establish
a speedup. They add 7,872.488 CPU seconds to the build measurements.
