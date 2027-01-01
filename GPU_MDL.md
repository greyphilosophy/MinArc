# Direct neural arithmetic coding in General

The new encoder uses a smaller context than the earlier XOR prototype.
Instead of eight independent bits conditioned on two bytes, a 64-unit
tanh network predicts all 256 possible next bytes from one previous byte.
A two-byte dense conditional table would need 16,777,216 frequencies.
This experiment caps it at 65,536 plus a shared row. This context choice
is a limitation, especially for text.

## What training minimizes

1. Count every transition, with previous byte zero at the start of a
   chunk. For this static architecture the counts are sufficient for
   full-batch training. Adam fits the network by categorical cross-entropy.
   There is no sampling of future decoder state. The transmitted model
   is learned offline from the whole chunk.
2. Train the row selection and quantization by two-part description
   length. For probability p the integer weight is 1 + floor(scale × p)
   with scale 255, 4095 or 65534. Each context may instead use the
   shared empirical marginal, quantized at 65534. Charge its ideal
   arithmetic loss plus eight times the actual additional serialized
   row bytes. Independent minima are optimal for this additive proxy
   given the four options per context and fixed mask. The shared row
   is always present. Ties prefer sharing, then the earlier scale.
3. At every scheduled checkpoint actually serialize and arithmetic-code
   the chunk. Retain the earliest shortest complete packet, replay it
   even if it loses, and replace the incumbent only on strict savings.
   No weights or step numbers need to be sent. The differentiable update
   itself does not differentiate through zlib or integer rounding.

## Wire and checks

MNAE inherits prior members. A neural frame starts with 0x05, uint32
model length and uint32 CRC32 of the original, both little endian.
The model has a 32-byte little-endian context bitmap, one shared row,
then active rows in ascending context order. Each row has a uint16
compressed length and a zlib stream of 256 positive little-endian uint16
weights. Zlib does not encode the data stream. The remaining bytes
are the arithmetic stream. The normal member and file SHA-256 digests
also apply. MNAD tag 0x04 remains read-only.

The coder uses half-open 32-bit intervals with cumulative integer
weights, E1/E2/E3 renormalization, two final bits and 30 zero lookahead
bits plus byte alignment. Decoding needs no training library. The
proofs in proofs/NeuralMDL.lean cover the additive gates, interval
partition and inverse, renormalization, termination budget under stated
assumptions, and the measured price comparison. They do not verify
Python, floating-point training, hashes, or all possible models.

## Calgary reference benchmark

Use the 14 files in research/calgary.sha256 order, with no separators,
as a single 3,141,622-byte chunk. The reader is installed in both cases.
There is no standalone executable in this comparison. Each neural total
includes the 48-byte archive header, 40-byte frame header, nine-byte
neural prefix, the entire model and the terminated stream. The mask and
row lengths are included in the model column.

| Updates | Active rows | Model | Stream | Archive |
|---:|---:|---:|---:|---:|
|64|220|30,770|1,488,226|1,519,093|
|256|222|31,990|1,478,462|1,510,549|
|1,024|221|32,159|1,477,575|1,509,831|
|4,096|221|32,471|1,477,447|1,510,015|

All four independent MNAE restores passed byte comparison. The previous
PR's NumPy simulation at 64 steps produced 1,215,031 bytes. The new
network loses to that candidate as well as to ordinary General. Changing
both the context and coder means this is not a controlled comparison of
entropy coders. The primary result is that an additional 128 bytes of
stream savings at 4,096 steps cost 312 bytes in model storage.

## Why more training cannot rescue this fixed context on Calgary

Let Q = 2^30. The normalized interval width is greater than Q. Each
symbol's interval fraction is at most p + 1/Q by integer rounding.
The expanded probabilities sum to 1 + 1/4194304 per row. Over this
input their aggregate normalization factor is at most four, proved in
Lean. For any normalized row, the product of probabilities for the
observed outcomes is at most the reciprocal of its multinomial
coefficient, because all permutations have equal probability and
their total probability is at most one. Apply this independently to
each fixed row. The counting argument does not require these row
permutations to form valid Calgary streams.

benchmark_neural.py splits counts into smaller blocks and sums the
floored binary logarithms of the block multinomials using integer
arithmetic. Concatenating permutations of fixed blocks embeds them
into the full row, making the estimate conservative. The measured
lower charge B is 11,548,244 bits. With k renormalizations, the final
width times 2^B is therefore at most 2^32 × 4 × 2^k. The stream has at
least k+32 bits. This gives **1,443,534 stream bytes minimum**. Lean
checks the implication from the aggregate inequality and empirical B.
It does not derive the multinomial argument or the input counts.
The result does not apply to longer or adaptive histories.

## Reproduction

After building the normal tools, install NumPy for the CPU reference.
Use fresh output names. Independent replay materializes a complete
archive for each checkpoint even when General would reject the member.

```sh
export OPENBLAS_NUM_THREADS=1
python3 benchmark_neural.py full.raw
python3 minarc.py compress full.raw reference.min -j 4
python3 minarc.py compress full.raw search.min --neural-cpu --gpu-steps 4096 -j 4
python3 minarc.py decompress search.min recovered
cmp full.raw recovered
python3 -m unittest test_gpu test_archive_dispatch
lean -DwarningAsError=true proofs/NeuralMDL.lean
```

For a Spark run use `gpu full.raw spark.min --require-cuda --gpu-steps 4096`
with the MinArc CLI. The PyTorch code uses CUDA tensors and the same
training equations. Hardware was unavailable for this measurement.

## Screening and timing

Ordinary opt-in GPU mode screens before importing PyTorch. Strict
`--require-cuda` and explicit `--neural-cpu` bypass screening so that
experiments actually train. For a quick conservative charge, split
each row into a binary tree of counts. The product of internal
binomial coefficients is its multinomial. At a split with counts x,y
and m = min(x,y), the binomial is at least C(2m,m), itself at least
2^(2m)/(2m+1) because the central coefficient is largest. The code
charges 2m − ceil(log2(2m+1)), which is conservative.
Repeat the two-bit expansion allowance per group of up to 3,145,728
symbols. On Calgary this weaker floor was 947,837 stream bytes. The
screen therefore kept the 621,718-byte incumbent member without
training. A standalone screen call took 0.501 seconds here.

The original Spark results were for the earlier XOR commit f06e27b.
They are not a CUDA benchmark of this revision. The Spark diagnostic
now requires CUDA, replays the normal chosen archive with CUDA hidden,
and separately requires a trained neural member with active rows to
beat literal storage on a synthetic fixture and restore under Python
-S. The diagnostic does not claim to beat General on that fixture.

### Timings on the local x86-64 reference host

| Stage | Wall s | CPU s | Peak KiB |
|---|---:|---:|---:|
| General encode |339.262|326.761|274688|
| General decode |91.327|88.270|169200|
| General plus forced NumPy search |431.327|422.012|274688|
| Selected archive decode |86.631|86.527|169024|
| Separate four-archive reconstruction benchmark including count bound |115.337|114.582|50548|

The forced search included 51.087 seconds inside the neural offer,
of which the training loop and probability export took 3.151 seconds.
These timings are individual runs on a shared host. Differences in
total time include load variation. The CLI reports parent plus waited
child CPU and the largest process RSS. No external training or weights
are required to restore a file. The separate experiment is validation
overhead, not part of production encode time. Development runs, builds,
Lean and CI are excluded. Both General outputs were identical and
restored exactly. See evidence/neural_mdl.json for hashes and timings.
