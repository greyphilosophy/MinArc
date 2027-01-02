# Matching earlier passages as a neural feature

Run from the root on Linux x86-64 using GCC 14.2, Python 3.12 and Lean 4.19.

```sh
for f in book1 obj2 pic; do
  python -m research.shortest_x86.capacity.match_features "/tmp/cal/$f" > "/tmp/$f-matches.json"
done
python -m unittest research.shortest_x86.capacity.test_match_features research.shortest_x86.capacity.test_residual_tokens
lean research/shortest_x86/capacity/MatchFeatures.lean
```

Pass --output to save the winning executable locally. This opt-in search
uses the same 32 experts, width 27, mask 12, guide (8,1), rates 9 and 7
over 64, steering 3/4 and 65,536 error threshold as the substitution
experiment. All three plans code the original bytes in order.

## How a match becomes a feature

Before decoding byte n, hash the last four bytes to one of 262,144 slots.
Look up the previous position before overwriting the slot. The earliest
possible position is four, leaving zero available as the miss sentinel.
Verify the full context on every fresh lookup. A collision can evict a
useful candidate but cannot create a false match.

* Latest repeats this lookup every byte.
* Continue retains the earlier passage while the predicted byte agrees
  with the actual byte. Advancing both positions together preserves the
  four-byte context, including overlapping runs. Every position still
  updates the dictionary for future lookups.

On a hit, each expert adds its own learned vector indexed by the suggested
byte to its hidden input. Training applies the same gradient increment as
for existing context rows. Misses skip both operations. Rows 24832–25087
were already allocated and unused. Both sides use the recovered prefix,
so the dictionary, embeddings and mode require no side stream. The
compiled code for each mode is included in its reader.

## Accounting and proof scope

The table adds 1,048,576 bytes of zero-initialized memory to the standalone
reader. It reuses the decoder's output buffer. The encoder separately keeps
a copy of the input for lookups. The ledger records the second ELF load
segment's memory size, arithmetic stream including termination, all other
ELF bytes, hashes, and concurrent-run timings. These timings are not a
controlled speed comparison.

For each plan the smallest of three builds was run with an empty environment
and working directory, stdin from /dev/null, and stdout compared byte for
byte. The plain images were also compared to the prior experiment. The
finite certificate covers six plans per input including the three prior
token substitution experiments. Tests link the recorded size lists to Lean.
Only the selected build per plan was replayed.

Lean models the index invariant, collision rejection, continuation,
prefix causality, reserved rows, abstract updates and reader break-even.
It does not model floating-point training or prove the compiled code
equivalent. The measured minimum only applies to these enumerated builds.

## Complete standalone sizes

| Input | Plain | Latest | Continue | Net saved | Continue packet | Continue reader |
|---|---:|---:|---:|---:|---:|---:|
| book1 | 244791 | 244423 | 242501 | 2290 | 240245 | 2256 |
| obj2 | 81720 | 78865 | 77519 | 4201 | 75263 | 2256 |
| pic | 54902 | 54452 | 51962 | 2940 | 49706 | 2256 |
| Sum of independent files | 381413 | 377740 | 371982 | 9431 | 365214 | 6768 |

Continuation reduced the combined arithmetic streams by 10,391 bytes.
Each reader grew from 1,936 to 2,256 bytes. The net reduction was 2.47%.
This is a comparison against the fixed neural configuration above, not a
full-corpus result. Each executable starts with empty dictionary state.
