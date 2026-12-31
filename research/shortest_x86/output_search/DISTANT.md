# Discovering distant near-copies

From the root, Linux x86-64, Python 3.12, NumPy, GCC 14.2, binutils 2.44,
one thread, whole input. Use new output directories. Keep generated images private.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m optimization.x86 output-distant /path/to/file out
python3 -m optimization.x86 output-distant /path/to/calgary cal-out --inherited
cd research/shortest_x86/output_search
python3 -m unittest test_distant test_inherit
lean -DwarningAsError=true Distant.lean
```

The default control is direct model 9. The optional inherited control uses
the existing Calgary screen and warm-neighbor vocabulary and checks its ELF
hash. Discovery sees only the flat bytes in either case. No archive format
changes. Pick the smallest replayed image, retaining the control on ties.
There is no external selector or side file at replay.

Inspired by the three XOR regions in [Immediata's submission](https://mattmahoney.net/dc/calgary-507906-r.zpaq).
This is a targeted rediscovery test, not held-out evidence. No third-party
code was imported. Index aligned 16-byte anchors, ignore common seeds,
probe all alignments and merge nearby hits on the same diagonal. Extend
exact edges, filter by mismatch density and greedily keep disjoint starts.
Among nearby triples of similar lengths with evenly spaced lags, try the
widest common span. XOR earlier bytes with later bytes in ascending order.
Decode the residual packet normally, then undo individual edits in reverse
order. This also works for overlapping sources. Only three starts, the
shared width and the lag rule need to be represented by the compiled loop.
The packet carries all mismatches. Sparse anchors, greedy filtering and
bounded triple search can miss better rules. Time and memory can be high on
large repetitive inputs. This search does not infer arbitrary schemas.

## Calgary

284 matches yielded one triple. Subtracting the manifest prefix after
discovery gives obj2 offsets 16618, 18715 and 21670. Raw lengths were
514, 512 and 512. The common 512-byte plan has four differing bytes.
Lags are 93593 + 5i. Both standalone images recovered 3141622 bytes.

| Build | Packet | All other ELF bytes | Total | Native CPU s |
|---|---:|---:|---:|---:|
| Inherited |676391|3289|679680|33.71|
| Affine |676175|3369|679544|41.24|

See distant.json for input/output hashes, wall and CPU by phase (encoding
includes compiler), peak RSS in KiB (self, children), and aggregate search
including both builds and replays. Single observations. The final CLI
makes inheritance explicit and shares header generation. Rechecked the
same discovered group and byte-identical relinks with the measured packets.
Lean proves abstract schedule inversion, lag interpolation, retention and
two-build arithmetic. Native compilation and measurement are empirical.

## Synthetic tuning probe

Generate a raw file with the following Python and run the default command.
A 23-byte edge discrepancy prompted the relative width tolerance. This
is a regression case, not independent validation. See distant_probe.json
for the 56136 to 55584 byte comparison.

```python
import random
data = bytearray(random.Random(141).randbytes(65536))
for k, i in enumerate([1009, 7503, 16001]):
    j = i + 35157 - 127*k
    data[j:j+4096] = data[i:i+4096]
    for l in range(53, 4096, 67):
        data[j+l] ^= 5
with open('probe', 'wb') as f:
    f.write(data)
```
