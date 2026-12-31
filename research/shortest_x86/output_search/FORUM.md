# Forum-inspired direct x86-64 portfolio

Run from the repository root on Linux x86-64 with GCC 14.2 and binutils 2.44.

```sh
python3 -m optimization.x86 output-forum /path/to/calgary /tmp/new-output
cd research/shortest_x86/output_search
python3 -m unittest test_forum
lean -DwarningAsError=true Forum.lean
```

Keep the resulting images private. Each contains the corpus. The directory
input checks all 14 hashes and encodes the manifest concatenation. The reader
emits this concatenation to stdout. Filenames and extraction into separate
files are outside this benchmark. Each trial links its own reader, executes it
with empty environment and closed input, and compares every output byte.
Mask selection needs no external decoder or selector. The packet includes
arithmetic termination. Overhead includes all other ELF bytes.

The [discussion](https://encode.su/threads/4634-Calgary-challenge/page2)
motivated small fixed-point experiments on output-predict model 9. These
are independent adaptations. The inherited schema and followers tracks
use different representations and are outside this comparison.

* 1 projects the complete smoothed order-one distribution into four
  signed contrasts. A light GRU with fixed gates' coefficients and recurrent
  connections trains only its prefix-specific output weights.
* 2 adds a second logistic stage on differences among three mixer scores.
* 4 uses a single-input online calibration neuron and exponential averaging
  of readout weights with integer truncation. Plain SGD needs no moment arrays.
  In combination it averages the whole correction layer.
* 8 infers pitch from repeated byte pairs, retrieves previous shape and
  patch continuations and feeds an agreement ReLU to the trained readout.
  The pitch search spans 2–256 bytes and runs across the whole stream.
* 16 discovers a generator from lagged copies and linear extrapolations
  with a decayed score over lags 1–16. A wrong guess only affects probability.
* 31 trains the corrections together. All features use decoded history.

Forum.lean proves feature properties and a finite minimum conditional on
measured packet and overhead values. It does not verify the C compiler,
machine code, or other subsets. Runtime verification is separate. CPU
figures in forum.json are user and system seconds. Per-row totals include
compilation, encoding, linking and replay. Native is replay alone.
Peak child RSS is the largest child in a fresh worker, not concurrent RAM.
The parent clock covers the portfolio, including orchestration. Parallel
wall times overlap. Development, tests and CI are outside benchmark timing.

|Mask|Packet|Overhead|ELF|Total CPU s|Replay CPU s|Peak KiB|
|---|---:|---:|---:|---:|---:|---:|
|0|700403|2085|702488|93.748|54.034|73216|
|1|699776|2512|702288|121.447|63.710|73600|
|2|703813|2299|706112|130.510|58.444|73344|
|4|699985|2231|702216|101.842|56.951|73216|
|8|695383|2681|698064|120.703|64.251|73728|
|16|700029|2515|702544|121.985|70.764|73216|
|31|698286|3490|701776|160.230|86.640|73984|
