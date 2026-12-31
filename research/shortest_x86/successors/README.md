# Successor votes on the Calgary word reader

The 4,096-word control from [followers](../followers/README.md) wins at
569,632 bytes. Adaptive smoothing at quarter scale saves five arithmetic
bytes but adds 142 packed bytes. It finishes at 569,769. The isolated
successor result on the older suffix reader does not transfer at the same
price. These are fitted Calgary measurements. General archives stay unchanged.

## Search

A row stores completed successor bytes with a ninth sentinel bit. At a
partial byte, only matching prefixes vote. The code reads before it
updates. No weights or ring entries travel with the image. The fixed
baseline uses 64 slots per preceding byte and four pseudocounts per side.

* Adaptive smoothing uses 1 + floor(total vote weight / 8) per side.
* Depth grows to 128 and 256 slots. The soft variants increase smoothing.
* An online index selector compares the previous byte with the XOR of
  the previous two bytes. It discounts accumulated absolute error
  differences by 1/64 and selects the better bank before observing the bit.
* Recency doubles the weight of the newest quarter of each ring.
* Shared smoothing uses the existing 12-bit PPM prediction as the prior
  mean. The PPM forecast is evaluated once. The ring remains separate.
* Joint combines all five. Half and quarter denote feature scaling.
  Ring storage is 512 × depth bytes per bank plus 1,024 cursor bytes.
  Even a 256-entry row uses only a 16-bit element per successor.

Each row below includes 42,267 seismic bytes, 19,102 remaining fixed
bytes, arithmetic stream and packed region. This is the linker partition.
The equivalent physical breakdown in followers accounts for 4,800 seismic
bytes inside the packed region and four implicit picture zeros. Both
layouts pay for the Linux loader, decoder, model constants and side data.

| Plan | Main | Packed at best | Columns | Rows | Pair CPU s |
|---|---:|---:|---:|---:|---:|
| large | 493831 | 14432 | 569632 | 569647 | 65.10 |
| plain | 493918 | 14562 | 569854 | 569849 | 61.98 |
| adaptive | 493867 | 14565 | 569801 | 569802 | 67.81 |
| deep | 493980 | 14556 | 569919 | 569905 | 44.48 |
| wide | 494053 | 14541 | 569975 | 569963 | 54.36 |
| index | 493954 | 14674 | 570002 | 569997 | 61.01 |
| recent | 493944 | 14599 | 569924 | 569912 | 51.90 |
| shared | 494181 | 14581 | 570131 | 570143 | 73.34 |
| joint | 494171 | 14705 | 570245 | 570266 | 67.54 |
| deep-soft | 493915 | 14550 | 569840 | 569834 | 62.36 |
| wide-soft | 493911 | 14551 | 569837 | 569831 | 55.40 |
| shared-half | 493882 | 14583 | 569834 | 569839 | 66.21 |
| joint-half | 493878 | 14719 | 569966 | 569967 | 78.91 |
| adaptive-quarter | 493826 | 14574 | 569769 | 569779 | 54.81 |

## Verification and reproduction

The screen compares 32,768 cached and direct decisions for each model,
then ranks 524,288 prefix bits. All plans progressed to 18,022,496 decisions.
The arithmetic reader checks the 18,014,432 coded bits, with 8,064 implied.
The shared recurrent, word and suffix forecasts depend only on decoded
history. The cache is private search data. Each linked reader regenerates
these forecasts. Both cache captures yielded identical features and
control predictions. The control ELF matched PR 135 byte for byte.

Use the MinArc root, Linux x86-64 GCC 14.2, Python 3.12 and Lean 4.19.
SEED is the PR 135 large image, SIGNALS the [suffix](../suffix/README.md)
teacher trace and CAL the 14 manifest originals. Use a new writable
directory per command. Native runs trusted code with empty input and
environment. Keep generated images and cache files private.

```sh
python3 -m optimization.x86 successors audit
python3 -m unittest research.shortest_x86.successors.test_successors
python3 -m optimization.x86 successors bench SEARCH SEED SIGNALS
python3 -m optimization.x86 successors native VERIFY SEED SIGNALS CAL
```

Successors.lean checks the integer voting, ring, credit, age and prior
properties. Prices.lean proves attainment and a lower bound on the 28
recorded prices only. The audit connects the prices to the measurements
and checks the winning receipt. This leaves compiler behavior, empirical
measurements, floating point and unseen models outside the proof.

The full search cost 873.830 CPU seconds, including both layouts and
setup with precomputed features. The pair costs above are included.
The recorded screen used 96.843 CPU seconds. Separate initial capture
and combined recapture used 426.548 and 539.775 CPU seconds. Reproduction
requires just the combined capture. Timing excludes prior seed and teacher
generation, exploratory prefix trials, debugging, proof checks and CI.

The byte-identical winner has the PR 135 standalone receipt (native.json).
A fresh baseline attempt (interrupted.json) received SIGKILL before output
after 1,345.728 CPU seconds. The cause is unknown. This failed attempt is
additional cost and supplies no reconstruction evidence.

The best addition adaptive-quarter reconstructed all 3,141,622 bytes
with cached forecasts (cached.json). The replay first rebuilt the inner
reader byte for byte, then substituted the forecasts and checked decoded
bits, file lanes and the manifest originals. It used 179.433 CPU seconds.
The native command repeats that check on the last plan and runs the
overall minimum standalone. The adaptive, quarter and retry receipts
record SIGKILL with no output on adaptive and two adaptive-quarter attempts.
No standalone success is claimed for these additions.

Measured CPU including captures and interrupted attempts was 5219.400 seconds.
The historical native receipt is excluded from this total.
