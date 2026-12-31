# Predictor grouping

Run from the repository root on Linux x86-64 with Python 3.11+, GCC and binutils.

```
python -m optimization.bench_partitions /path/to/calgary
python -m research.shortest_x86.predictor_groups /path/to/calgary
python research/shortest_x86/standalone.py input output.run --predictor-groups
lean -DwarningAsError=true proofs/PartitionGain.lean
```

The segment discovery API and the standalone flag are opt-in. Default readers
continue to decode old packets. Older readers cannot decode segment mode 10.
The mode stores a permutation of sixteen equal-width blocks in eight bytes,
high nibble first, followed by raw DEFLATE. Each nibble names the original
destination. The remainder stays at the end. The standalone variant uses
a four-byte little-endian page count, one such map per 65536-byte page
(including a short last page), then a single solid raw DEFLATE stream.
The new reader keeps the dictionary in encoded order and scatters into
a private output copy. A map is charged even when the order is unchanged.

Each block gets seven costs from level-one raw DEFLATE on its original bytes
and first differences at distances 1, 2, 4, 8, 16 and 32. Try absolute costs
and costs relative to the original. For each, try sorting by best predictor
then cost vector, and nearest-neighbor traversal by Manhattan distance.
The decoder never computes these costs. All selectors compare actual lengths.
The native search ranks orders by finishing a copy of the stream, retaining
the winning unflushed state. This greedy step can miss better future matches.

## Full Calgary measurements

See evidence/predictor-elf.json and evidence/predictor-segments.json. All
3,141,622 input bytes were compared on each selected replay. Single process,
Python 3.12.16. Timings include competing candidates and reader compilation
in the ELF search. Peak RSS is the largest process high-water mark observed
so far, not an isolated reader measurement.

| ELF | Header and length | Reader | Maps with count | Stream | Total |
|---|---:|---:|---:|---:|---:|
| Fast DEFLATE |184|1603|0|1020745|1022532|
| Byte orders |184|1907|388|1020019|1022498|
| Plus predictor orders |184|1907|388|1019598|1022077|

The cheapest complete ELF saved 455 bytes from fast DEFLATE. The total
search with three replays used 15.316 CPU seconds, 38.140 wall seconds
and 25,124 KiB peak RSS. The winning replay took 0.124 CPU seconds.
Lean checks the finite price comparison including the literal fallback.
The prices and ELF behavior are externally measured. No global ordering
optimum or improvement to the separate neural compressor is claimed.

Separately, the 48 page packets fell from 1,064,930 to 1,064,442 bytes
with seven improved pages and 3.256 additional CPU seconds. Totals include
headers and schedules but assume a shared Python reader and external output
length. No new segment reader code is needed over the earlier mode 10.
