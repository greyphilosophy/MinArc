# How close is this page to its best description?

MinArc can now measure a gap, prove a negative result within a bounded
language, and produce a witness when a transformation succeeds. Search is
opt-in. The default General encoder and all existing formats remain available.

```sh
bash core/build.sh
python3 minarc.py compress original example.min --reconstruct --frontier 2 -j 1
python3 minarc.py test example.min
python3 minarc.py decompress example.min restored
cmp original restored
```

The CLI's `frontier` report gives lower and upper bounds on **whole archive
bytes**, including the 48-byte header and 40-byte member frames. Upper is
the actual archive size. Lower is the sum of the per-member minima between
the fixed incumbent and a valid lower bound for the new representation.
The old packet wins ties. With no limit, the gap must close. Adding
`--frontier-limit 23` caps full opcode evaluations per page, counting
duplicates. Identity is free. Prefix probes, encoding and verification cost
additional CPU. This is a work count, not a deadline.

The search universe is the selected incumbent per chunk plus one new V
member per chunk. That member uses an independently chosen program for
each page. A closed gap says nothing about other chunk boundaries, a
different entropy coder, unbounded programs or the speed of a decoder.
The same installed decoder is assumed for all files. There is no charge
for distributing Python or decoder source in the archive objective.

## Example of progress without a smaller archive

A development fixture contains 4,096 random three-bit values after two
cumulative sums modulo 256. The best program subtracts the previous byte
twice. The transformed page needs 1,536 bytes of three-bit fields plus
one control byte and two opcodes. With a member tag and archive framing
that is 1,628 bytes. The incumbent used 3,902.

| Full evaluations allowed | Page lower | Page upper | Can the page fit in 1,200 bytes? |
| ---: | ---: | ---: | --- |
| 1 | 3 | 4,097 | Unknown |
| 22 | 969 | 4,097 | Unknown |
| 23 | 969 | 1,539 | Unknown |
| 100 | 1,023 | 1,539 | Unknown |
| 506 | 1,539 | 1,539 | No |

The best packet was known at step 23. The later work closed the proof
gap. Only six of 22 possible first instructions admit a depth-two
improvement over the identity page record. All are deltas, with lags
1, 2, 4, 8, 16 or 27. Each winning branch ends with delta at lag 1.

## Inspect one page

The audit accepts 1 through 4,096 bytes. Its unit is a **page record**,
excluding the V tag and outer frames. A target file is the desired
transformed state before packing. Input length is preserved, including
leading zeros. Choose new paths for all outputs.

```sh
python3 -c 'from optimization.bench_frontier import examples; open("page.bin","xb").write(next(examples())[1])'
python3 -m optimization.frontier_audit page.bin --depth 2 --limit 23 --goal 1200
python3 -m optimization.frontier_audit page.bin --depth 2 --branches --goal 1200 --save page.json
python3 -m optimization.frontier_audit page.bin --verify page.json --lean Page.lean
python3 -m optimization.frontier_audit page.bin --target desired.bin --depth 3
```

* `--goal N` returns yes for a witness at or below N, no for a lower
  bound above N, and unknown otherwise.
* `--branches` repeats the search for every fixed first opcode. The
  effective depth includes that opcode. Each suffix gets its own work
  limit. Separate searches preserve the answers for equivalent branches.
  The comparison uses the bitpacked identity record as its incumbent.
* `--target` does a separate exact reachability query at the selected depth,
  independent of the pricing limit. It searches forward from the input and
  backward from the target using inverse operations. The two searches keep
  shortest paths per exact byte state and join on equal states. Any path of
  length at most d can be split into parts of lengths at most ceil(d/2)
  and floor(d/2). If they cannot meet, the target is unreachable.
* `--save` records the input digest, expanded paths, exact-state aliases,
  depth, witness and interval. `--verify` independently rebuilds the search
  cut from the input and certificate. It recomputes transforms with scalar
  operations, all nine width prices with histograms, and the lower bound
  of every omitted branch. It validates each alias, the selected packet
  and its inverse. The JSON does not have to be shipped with the archive.

## Language and bounds

The 22 one-byte instructions in [transforms.py](../optimization/transforms.py)
are lagged subtraction modulo 256 (codes 0–7), lagged XOR (8–15), complement,
bit reversal within each byte, signed zigzag, inverse zigzag, Gray and inverse
Gray (16–21). Both lag families use 1, 2, 4, 8, 16, 27, 32 and 64 bytes.
The first lag bytes are kept. Each program runs left to right and decodes
in reverse order. Depth 0, 1, 2 and 3 include respectively 1, 23, 507 and
11,155 syntactic programs. Search may be expensive, particularly at depth 3.

For n bytes and k low bits per byte, let e count values at least 2^k.
The full payload price in bytes is

```text
ceil(n*k/8) + (0 if e == 0 else min(ceil(n/8) + e, 2 + 3*e))
```

Minimize over k from 0 through 8, then add 1 + program length. A probe of
the first floor(n/8) bytes bounds the stopping price by using the observed
e with the full n. This uses no statistical extrapolation. All operations
are causal. For a fixed program the bound is sharp given that prefix.
Append zeros to the transformed prefix and invert the program to construct
a compatible completion attaining the bound. Different programs may need
different completions.

Crucially, another instruction can remove exceptions. For a nonterminal
node the safe floor is the smaller of the stopping bound and the descriptor
price plus one more opcode. A branch meeting or exceeding the incumbent
cannot improve it. The queue processes the smallest bound first. Exact
byte equality at no greater depth lets one representative cover the other's
entire suffix space. Prefix matches and hash matches alone never suffice.
The reported lower endpoint is the smaller of the witness price and all
pending subtree floors. Pruned and pending counters count subtree roots.

## MNA7 wire format

MNA7 retains MNA6's chunk-size bank flag and may mix previous members with
V members. It is emitted only for a strict V win. Older readers need an
update to read MNA7. The V tag is one ASCII byte followed by one record
per 4,096 output bytes, including a final short page. No new length is
needed. The control byte contains k in bits 0–3, program length in 4–5
and exception mode in 6–7. Opcode bytes precede low fields packed
least-significant bit first. Unused padding bits are zero.

Mode 0 omits exceptions. Mode 1 stores a bitmap with low bit first and a
high byte for each set position in order. Mode 2 stores a little-endian
uint16 count and ascending pairs of uint16 position and high byte.
Mode 3 is invalid. Each exception high byte must be nonzero and fit in
8−k bits. Every selected V member is replayed before it can win. The
existing outer digest and strict length checks still apply.

## Proofs and validation

Run `python3 selftest.py` and `bash proofs/check-v1.sh` with the pinned Lean
toolchain. No new runtime dependency is required.

* [TransformBytes.lean](TransformBytes.lean) proves the concrete operations
  reversible, prefix causality, low/high recombination, admissible width
  and group bounds, and attainment of the fixed-program prefix bound.
* [Frontier.lean](Frontier.lean) proves eligibility, equal-state replacement,
  inverse and commutation rules under their hypotheses, shortest-path
  meeting, interval closure, three-way decisions and framed aggregation.
* [TransformPage.lean](TransformPage.lean) supplies the 22-opcode checker.
  The standard proof run regenerates a concrete example with 12 triangular
  numbers. The kernel checks a five-byte optimum over all 507 descriptions
  through depth two without trusting the Python search trace.

To check a generated Lean file after building the three modules, set
`LEAN_PATH` to the root containing their `proofs/*.olean` files. For example,

```sh
build=$(mktemp -d)
mkdir "$build/proofs"
export LEAN_PATH="$build"
for m in Frontier TransformBytes TransformPage; do
  lean -DwarningAsError=true -o "$build/proofs/$m.olean" "proofs/$m.lean"
done
lean -DwarningAsError=true Page.lean
```

The default Lean export checks a ledger grouped by depth and evidence type,
retaining each group's minimum. It assumes Python's validated coverage
and measurements. Add `--concrete` to include **source bytes** in the Lean
file and check the actual program space separately. Use tiny inputs for
that option. Kernel reduction on larger cases may exceed resources.
Lean models prices and byte transforms. It does not verify the Python
parser, implementation correspondence, existing native encoders or I/O.

## Paired benchmark

[JSON receipts](../evidence/frontier.jsonl) include input and output hashes,
full sizes, CPU and wall seconds, peak individual process RSS, versions,
flags and counters. Reproduce with `python3 -m optimization.bench_frontier`
in a checkout containing f2576d5. The baseline uses `--reconstruct` and the
trial adds `--frontier 2`, both with 8 MiB chunks and one thread.

| Input | Baseline archive | With frontier | Saved |
| --- | ---: | ---: | ---: |
| Double cumulative sum | 3,902 | 1,628 | 2,274 |
| High nibbles and four exceptions | 2,402 | 2,153 | 249 |
| Repeating byte ramp | 118 | 97 | 21 |
| Text | 3,910 | 3,910 | 0 |
| Binary | 17,220 | 17,220 | 0 |
| Mixed | 29,495 | 29,495 | 0 |
| Repeats | 163 | 163 | 0 |
| Noise | 32,857 | 32,857 | 0 |

All 17 runs including one limited trial recovered exactly. The first
three are designed examples. All five controls retained byte-identical
archives. All 46 pages in the complete trial closed their gaps. On the
ramp, 506 prefix probes sufficed to prune 483 branches with only 23 full
evaluations. On double sum the optimizer did all 506 evaluations. Summed
single-run encoder/decoder CPU was 12.20/1.07 seconds at baseline and
11.01/0.49 seconds with the new option. Load and startup vary, and the
search adds work. These results establish neither a speedup nor general
compression gains on Calgary or enwik9.
