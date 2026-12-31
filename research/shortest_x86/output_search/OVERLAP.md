# Overlapping continuation sets

Run on Linux x86-64 with GCC 14.2, binutils 2.44 and the repository's Lean
toolchain. Use a new private directory. Every ELF contains the input.

```sh
python3 -m optimization.x86 output-overlap /path/to/calgary /tmp/overlap
cd research/shortest_x86/output_search
python3 overlap_check.py /tmp/overlap | diff - OverlapPrice.lean
lean -DwarningAsError=true Overlap.lean
lean -DwarningAsError=true OverlapPrice.lean
python3 -m unittest test_overlap test_compact_grammar
```

The search accepts the 14-file manifest directory or a single byte stream
containing the resource fork required by the compact grammar model. It
keeps the augmented small reader unchanged as mode 0. The new search
does not change any archive format, default or previous search universe.

At each bit the full set of continuations gets 14 of 16 slots and uses the
existing learned forecast p/4096 within that set. Mode bit 0 enables a
singleton containing the next bit of the active four-byte-context match.
Mode bit 1 enables a singleton continuing a copy of the previous byte
while the decoded prefix agrees. Each enabled, available singleton gets
one slot. Unused slots return to the full set. The two routes can agree,
in which case both contribute their own mass. For example, with p=2048
and two votes for one, the combined forecast is 2304/4096. There is no
route index. We round the combined one mass once and use its complement
for zero. The mixture also changes subsequent learning through the
prediction error. This is a causal bit mixture with fixed slot weights,
not marginalization over whole documents or an optimized prior.

Overlap.lean checks the signed correction identity, normalization,
support, rounding and retention of the old option. OverlapPrice.lean
certifies the minimum of four measured integer costs. The Python audit
checks the control hash, costs and output receipts and optionally reads
the private images. Native execution and the compiler are empirical
parts of the evidence. No global lower bound follows from these runs.

## Full Calgary (in sample)

One continuous stream of 3,141,622 bytes in manifest order. All four
executables returned the exact input in fresh directories with empty
environment, null stdin and no stderr. See overlap.json for hashes,
per-stage wall and CPU times and memory. No other model, framing, route
table, file list or selector is needed to run an image.

| Mode | Packet | ELF overhead | Total | Setup CPU s | Native CPU s |
|---|---:|---:|---:|---:|---:|
| Control | 695682 | 2790 | 698472 | 56.283 | 56.104 |
| Match | 696044 | 2821 | 698865 | 63.143 | 52.938 |
| Repeat | 864470 | 2833 | 867303 | 64.560 | 53.099 |
| Both | 856218 | 2849 | 859067 | 55.107 | 58.704 |

The packet includes termination. Overhead includes 232 header bytes and
all code, with no trailer. BSS is 76,974,224 bytes per image. The largest
reported child peak was 75,520 KiB. Four single-threaded trials ran
concurrently. Setup includes encoder compilation, encoding, trace and
assembly. Total through selection, including reader compilation, linking,
native replay and process overhead, was 462.445 CPU s and 191.433 wall s.
A preliminary replay of the prior 698904 image separately consumed
63.283 CPU s and 109.913 wall s. Development, tool installation, receipt
formatting, proof checks, tests and CI are outside these benchmark times.
The receipt was converted from a winning mode index to the standard
incumbent schema after timing. No candidate prices changed.

The repeat route forces at least 1/16 probability on the last byte's
first bit even when the model confidently predicts the opposite bit.
Prefix agreement alone was a poor admission criterion in this grid.
The match route also lost before charging for code. These prices apply
only to this independent reader and these weights.
