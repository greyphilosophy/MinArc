# Five neural mechanisms on the width-64 reader

The best of 28 complete programs is **569,173 bytes**. Neural retrieval
reduced the arithmetic stream by 433 bytes while adding 328 packed bytes
over the [PR 198 control](../width_tiers/README.md). It helped both
text and executable data. Their estimated log losses fell by about
361 and 72 bytes respectively. These estimates describe the same stream
and are not additional savings.

## Scope

These are compact experiments inspired by the 507,906-byte Calgary
archive (SHA-256 8cb9b1a017ee63c2793ff43844c0cf35a8efac26d1118555afea97c4c539e273).
No submitted decoder or corpus bytes are included. Keep PR 198's total
width of 64, 4,096 resident words and probability-based eviction. Train
on decoded data only. No weights or decisions are sent independently.

* **ensemble** partitions the diagonal recurrent state into four
  separately seeded 16-coordinate groups. Each learns its own logit
  error. Average the logits and retain the concatenated state for word
  prediction. This tests diversity at fixed width. The reference has
  four much larger gated networks and different context features.
* **credit** backpropagates the current byte's error through stored
  states and input indices. The horizon starts at two and doubles at
  4,096 and 65,536 bytes, capped by available history. Each lag applies
  the squash derivative and propagates through the fixed 0.75 carry.
  This is a schedule based on progress, with an online update every
  byte. There is no gradient through intervening optimizer steps.
* **seed** initializes a newly assigned or recycled word's weights to
  one quarter of the pre-spelling context vector after clearing the
  victim. Seen words keep learning normally. The same-context dot
  product improves in isolation. The full result shows that this
  alone does not guarantee calibrated predictions.
* **recall** enables MinArc's existing retrieval machinery on this
  width and retention policy. Normalize and quantize the 64-state
  query, score 32 prior examples for the previous byte using signed
  dot products and an age penalty, then pool their next bytes with
  a PPM prior. Reserve a separate mixer channel so the lexical signal
  cannot overwrite retrieval. Insert only after seeing the whole byte.
* **adaptive** clips output weight gradients to ±0.25, updates a
  per-coordinate second moment by 1/64 of the discrepancy, and scales
  by 0.125 divided by the square root of that moment plus 1/256 under
  the radical. Hidden gradients still use the old output weights.
  This tests one numerical learning rule, without adding gates or
  changing the weight storage format.
* **joint** emits all five edits in one predictor. Its price does not
  equal the sum of the individual changes. The remaining intermediate
  subsets were outside the experiment.

## Full Calgary measurements

Each row summarizes two reader orientations times two packing keys
(0 and 87). The winning retrieval build uses columns and key 0.
Each forecast covers 18,022,496 decisions, including 8,064 inferred
training bits. Main + packed + 61,369 equals ELF size. Fixed bytes
include 37,467 seismic samples, 4,573 breaks, 18,249 picture data
and 1,080 loader and masks. Packed includes decoder, constants and
4,800 seismic header bytes. No auxiliary file is needed to decode.

| Model | Main | Packed | ELF | Change | New CPU s | Extra state B |
|---|---:|---:|---:|---:|---:|---:|
| Control |493456|14453|569278|0|0|0|
| Ensemble |493718|14536|569623|+345|486.835|8|
| Credit |493588|14589|569546|+268|486.048|2144|
| Seed |493873|14479|569721|+443|491.764|0|
| Recall |493023|14781|569173|−105|499.469|689224|
| Adaptive |493597|14524|569490|+212|487.791|65536|
| Joint |494114|15028|570511|+1233|517.909|756912|

Extra state measures changes in sizeof(Expert) plus changed static
arrays on the build ABI. It excludes scratch stack, allocator effects
and unchanged arrays. Retrieval alone adds 3,144 instance bytes plus
686,080 static bytes. The storage probe is in storage.py.

The six new forecasts, setup, arithmetic coding, compilation, linking,
repacking and handoff checks took 2,969.816 CPU seconds. The storage
probe adds 2.955. PR 198's control is reused (663.884 CPU seconds
historically). Wall times overlap. See grid.json and storage.json for
unrounded parent and waited-child timing. The seed, teacher signals,
prior experiments, development, routine tests, Lean and CI are excluded.

## Evidence and replay

FiveExperts.lean proves coordinate and averaging bounds, finite history
and ring separation, derivative contraction, same-context seed gain,
quantized score and cutoff bounds, clipping and moment bounds, and
the full-cost improvement criterion. The real-valued operations are
modeled by scaled integer identities or inequalities. No claim of
floating-point equivalence is made. Prices.lean proves the attained
minimum of the measured table. The audit pins its order, generated
sources, coded counts, correlated layouts, prices and native receipt.
Only the winner has a new standalone replay. Other new builds have
inner-image handoff checks. The certificate does not cover alternative
hyperparameters, new mechanisms or the champion's programs.

Use GCC 14.2, x86-64, fresh private directories and the original seed,
manifest files and signals described in [suffix](../suffix/README.md).
Bench regenerates the control too. Build recreates the four layouts of
the winning model. Native also executes its selected image.

```sh
cli=research/shortest_x86/frontier_cli.py
python3 "$cli" five-experts audit
python3 "$cli" five-experts bench SEARCH SEED CALGARY SIGNALS
python3 "$cli" five-experts build BUILD SEED CALGARY SIGNALS
python3 "$cli" five-experts native VERIFY SEED CALGARY SIGNALS
python3 -m unittest research.shortest_x86.five_experts.test_five
```

## Standalone receipt

The 569,173-byte ELF returned zero with empty stderr in a fresh
directory, empty environment and stdin from /dev/null. Its 3,141,622
output bytes matched all 14 originals concatenated in manifest order.
SHA-256 of the ELF is
`d51ceefb3b4ea1df645868a3973680e8ab2d62db7570dddde4b2aabaa9fb75fb`.
The successful replay took 1,454.297 CPU seconds, 1,456.354 wall seconds
and 798,492 KiB peak child RSS. Total new measured CPU including search
and storage probe was 4,427.067 seconds. See native.json.
