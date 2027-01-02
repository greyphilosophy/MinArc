# Spark agent instructions for PR 237

Run on one DGX Spark at a time per experiment. Use Linux AArch64, Python
3.10+ and GCC 14 (g++ and GNU binutils). This is a native CPU experiment,
with no CUDA or QEMU requirement. Avoid concurrent memory-intensive jobs.
Each width-512 process reserves 34,629,222,400 bytes of model tensors
plus counts, output, stack and runtime. Check free RAM, process limits and
cgroup headroom first. Allow more than 40 GiB free and an 8 MiB stack.
Keep executable files local. Use a fresh results directory.

From a checkout of research/nonlinear-width-book1 containing spark512.py,
set BOOK to the unmodified Calgary book1 file. The driver checks its SHA-256.
Run these commands at the repository root.

```bash
set -eu
: "${BOOK:?set BOOK to the absolute book1 path}"
runner=research/shortest_x86/capacity/spark512.py
out=$(mktemp -d "$HOME/minarc512.XXXXXX")
echo "$out"
git rev-parse HEAD > "$out/revision.txt"
g++ --version > "$out/compiler.txt"
uname -m > "$out/machine.txt"
free -h
ulimit -s
python3 "$runner" "$BOOK" --smoke --directory "$out"
python3 "$runner" "$BOOK" --prefix 4096 --directory "$out"
python3 "$runner" "$BOOK" --prefix 65536 --directory "$out"
python3 "$runner" "$BOOK" --directory "$out"
```

The smoke pass exercises 512 available slots at width 8 on 32 bytes.
Subsequent passes use width 512. Each pass runs 32, 64, 128, 256 and 512
active slots serially, including the fully dense control. For two hosts,
append --active 32 64 128 256 on one and --active 512 on the other
after the smoke test. Resume interrupted stages by specifying only unfinished
active counts. Return the JSON reports, revision, compiler and architecture.
Never upload the .run files. Do not pool native ARM and x86 ELF sizes.

Every native image has one build price (-Oz -fno-tree-ter, large code model).
The encoder and standalone use the same native target and disabled FMA
contraction. The reader executes with empty environment, null stdin and
empty working directory. A JSON result requires exact replay. Each prefix
is encoded and terminated independently. It can reveal instability and
measure throughput but does not certify full-corpus savings. Use the full
length to rank candidates and recheck any promising plan on x86-64.

## Why this grid

For K active experts keep K−8 shared and select eight from one of
61, 57, 49, 33 or 1 banks respectively. The previous two bytes interpreted
as an unsigned big-endian integer modulo the bank count select the bank.
All banks are visited on full book1. The private fraction changes with K.
This is a scaling experiment with fixed rates, steering and phase budget,
so a loss does not rule out retuning at the larger width. Compare within
this experiment using stream, reader, total, writable bytes and seconds.
Sparse.lean proves static capacity and conditional price bounds before
running anything. It supplies no learned loss forecast.

## Local preflight and conditional targets

On Linux x86-64 GCC 14.2, all five smoke images passed. Full-width
readers linked against a four-byte placeholder packet with LENGTH=768771.
Each reserved 34634185475 writable bytes. The packet offsets below give
the expected overhead if link layout remains unchanged. These are not
Spark prices. The full-width encoder failed locally with SIGSEGV on a
machine with under 10 GiB RAM. The diagnosis is unconfirmed. Verify the
native large-model pass on Spark before launching full experiments.

| Active | x86 packet offset | Largest stream beating 239741 bytes |
|---:|---:|---:|
| 32 | 2504 | 237236 |
| 64 | 2488 | 237252 |
| 128 | 2520 | 237220 |
| 256 | 2520 | 237220 |
| 512 | 2216 | 237524 |
