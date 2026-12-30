# Learning weights from decoded bits

Mode 17 competes in General on ordinary groups from 32 KiB through
8 MiB, including both endpoints. It uses the same independent mode 8
forecasts as [mode 16](ARITHMETIC_FIT.md). All previous offers remain
eligible. The six rate bytes precede the arithmetic body. No learned
offsets, sample traces or optimizer state are sent.

## What the decoder learns

Each bit activates one entry in each of six disjoint tables. Each entry
starts at zero. In order, the keys are bit position, probability bin,
depth and match flag with bin, preceding byte's top three bits with
position, confidence bucket with depth, match flag and position, and
preceding high bits with position and bin. The bin is the top five bits
of the mode 8 forecast. The 4,712 signed offsets use 18,848 bytes of
working memory. The prior predictor learns from its own forecasts.

Let q denote the original probability and w the six active offsets.
The learner uses m = clip(1 + Σw, ½, 2) and p = qm/(1−q+qm). After
decoding y each active entry moves by ηᵢ(y−p) and is clipped to ±3/8.
All six updates use the same pre-update prediction. The reader uses Q20
offsets, Q16 probability rounded to nearest and clamped to [1,65535],
and rates rᵢ/16384. Each offset increment in integer units is
trunc(rᵢ(65536y−P)/1024), where P is the integer probability.
A zero rate disables a bank. An updated reader is required.

## How the encoder picks rates

In the smooth recurrence each entry carries six derivatives, one per
rate. For column k let sₖ be the sum of the active derivatives, reset
to zero if m clips. Put zₖ = sₖ/m. The probability derivative is
p(1−p)zₖ. Row i of the active Jacobian receives the increment

    1[i=k] (y−p) − ηᵢ p(1−p) zₖ.

A saturated offset resets its row to zero. Cross terms propagate the
effect of changing one bank through the error observed by every other
bank. The smooth fitting pass accumulates gₖ = Σ(p−y)zₖ and diagonal
Fisher information Fₖ = Σp(1−p)zₖ². Starting from 8/16384 in every
bank, take five steps of −0.65gₖ/(1+Fₖ), projecting to [0,255/16384].
After each step round the rates and price every distinct proposal with
the actual integer learner and terminated coder. Keep the least total
bytes. Exact ties retain the first offer in production order.

[Lean](DecodedGradient.lean) proves address separation, bounded integer
updates, zero-rate invariance, the algebra of a Jacobian entry, the
direction of the unprojected step, causal state agreement given an
exact bit channel, and finite selection including the measured prices.
The derivative identity takes the local probability derivative as input.
The smooth approximation, native implementation, measured lengths and
coder correctness are outside the proof. No global optimum over rate
vectors, contexts or partitions is claimed.

The [tests](../research/test_gradient.cpp) compare all six columns with
central differences and exercise the public native reader on generated
packets. A [separate implementation](../research/verify_gradient.cpp)
reconstructs updates, uses the same range coder, reprices the ten bodies
and compares both winning model packets byte for byte.

## Reproduction

Build with `bash core/build.sh`. Follow the mode 16 reproduction steps
in [Arithmetic Fit](ARITHMETIC_FIT.md) to populate the parent directory
with raw concatenations, event files, the nonregional controls and the
previous winning wires. This audit expects the recorded corpus hashes,
one ordinary group at the end and exactly five distinct updates for
each benchmark. Keep Python assertions enabled.

```sh
parent=../fitbench
d=../grad
mkdir "$d"
g++ -std=c++17 -O3 -ffp-contract=off -fopenmp research/gradient_replay.cpp -lz -o "$d/replay"
g++ -std=c++17 -O3 research/verify_gradient.cpp -lz -o "$d/check"
for n in Calgary Canterbury
do
  cp "$parent/$n" "$parent/$n.events" "$d/"
  python3 -m research.bench_gradient fit "$d" "$n"
  python3 -m research.bench_gradient decode "$d" "$n" "$parent"
done
python3 -m research.check_gradient "$d" "$parent" > "$d/report.json"
python3 -c 'import pathlib,sys; assert pathlib.Path(sys.argv[1]).read_text() in pathlib.Path("proofs/DecodedGradient.lean").read_text()' "$d/measured.lean"
lean -DwarningAsError=true proofs/DecodedGradient.lean
python3 -m unittest -v test_gradient test_general_weights test_joint_general.Joint.test_cli
```

## Full corpus measurements

Both public CLI decodes matched the raw concatenations byte for byte
and by SHA-256. See the [receipts](../evidence/decoded-gradient.json)
for digests, rates, gradients, individual proposals, elapsed times and
resource accounting.

| Bytes | Calgary | Canterbury |
|---|---:|---:|
| Input | 3,141,622 | 2,810,784 |
| Prior archive | 622,922 | 329,470 |
| Header and frame | 88 | 88 |
| JX01, region and group metadata | 83 | 57 |
| Numeric and image streams | 62,095 | 20,213 |
| Ordinary arithmetic body with termination | 560,514 | 308,993 |
| Rate bytes | 6 | 6 |
| **Complete archive** | **622,786** | **329,357** |
| **Saving** | **136** | **113** |

| Ordinary group including rates | Calgary | Canterbury |
|---|---:|---:|
| Earlier winner | 560,656 | 309,112 |
| Update 1 | 560,675 | 309,057 |
| Update 2 | 560,524 | 309,025 |
| Update 3 | 560,520 | 309,013 |
| Update 4 | 560,527 | 308,999 |
| Update 5 | 560,525 | 309,001 |

The winning rate numerators are [3,0,11,10,1,26] and [0,5,13,8,7,57].
Both learners favor the most detailed previous-byte/position/bin table.
The arithmetic bodies saved 124 and 101 bytes. The remaining 12 bytes
per archive came from replacing the previous 18-byte descriptor.

The shared native reader is 60,024 bytes. Its installed size including
the Python front end and bank module is 93,248 bytes, so charging that
reader once gives 716,034 and 422,605 bytes respectively. The default
reader including restore is 169,760 bytes. The default component set
is 727,207 bytes including the 248,504-byte encoder (+8,200). These
ordinary archives require a compatible installation. Host runtimes and
system libraries are excluded. No self-extractor was produced.

## Resource costs

| CPU seconds | Calgary | Canterbury |
|---|---:|---:|
| Earlier competition with its framing | 997.743 | 847.519 |
| Five derivative passes and packet trials | 41.555 | 37.294 |
| New staging, hashes and framing | 1.445 | 0.570 |
| **Staged encode** | **1,040.744** | **885.383** |
| **Public CLI decode** | **295.234** | **253.516** |
| External byte comparison | 0.036 | 0.044 |
| Independent repricing | 13.717 | 13.779 |
| Audit driver including selector replay | 0.484 | 0.401 |

The staged sum charges the prior full competition from PR 53, including
its reused controls, extra trace I/O and mode 8 cross-check. It adds
fresh mode 17 replay and assembly from SHA-256 checked inputs. It is
not a fresh end-to-end encode timing. Production shares the existing
trace in memory. Peak process RSS in KiB was 84,120 / 76,508 for the
added stage, 274,432 / 274,304 for the largest earlier stage and
168,800 / 168,032 for decode. The new decodes took more CPU than
the prior measurements (173.655 / 206.338 seconds). Runs were under
different host contention, so this does not isolate incremental cost.

Rebuilding the changed production binaries cost 155.737 CPU seconds.
The final Lean check cost 11.457 CPU seconds. These, verification and
development work (instrumentation builds, test runs and retries) are
outside the compression totals. Development work was not metered as
a whole.
