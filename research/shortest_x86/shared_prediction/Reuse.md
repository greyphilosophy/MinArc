# Reuse within the long20 reader

Start from PR #245 index 43. After running shared_prediction.bench, run
`python -m research.shortest_x86.shared_prediction.reuse WORK SEED`
with the same private work directory and pinned executable. The screen
creates a fresh WORK/reuse, compares all 16 executable prices and hashes
against reuse.json and verifies the smallest standalone. As in the parent
benchmark, use only trusted local build inputs and the same toolchain.

| Flag | Change | Standalone bytes when applied alone |
|---|---|---:|
| 0 | Control | 569084 |
| 1 | Read ppm.prefix before ppm.learn advances it | 569085 |
| 2 | Pass the baseline logit from channel 17 construction to consult | 569084 |
| 4 | Form two increments per channel and select by row | 569112 |
| 8 | Retain three word-context pointers from scoring to training | 569105 |

Mask 3 wins this grid at 492914 stream + 14790 packed + 61369 fixed =
569073 bytes. The fixed portion includes 37467 geo, 4573 side, 18249
raster and 1080 framing and mask bytes. No extra transmitted state. These are
fixed-stream prices. Each mask matched the first 65536 forecast records.
Only the control and winner have full replay and recovery evidence.

Channel 16 is a bounded difference of stretch values. The control doubles
it and halves it again for consult. Reuse the sum before the scaling.
The prefix from the low byte of signal 7 matched the running bit tree
on every one of 18022496 records. This requires starting at 1 and resetting
after every complete byte. The winning probe built with -O3 -ffp-contract=off
matched the control byte for byte (72089984 bytes, SHA-256
e8df51cb416702dbaa4da22c7b9b2726d2cb6a7217a7ecebad962c3ce1ae3379).

The standalone ran with empty environment and working directory, no input,
exit 0, no stderr, and all 14 Calgary hashes matched. See reuse_native.json
for seconds and peak RSS in KiB. CPU time rose from 1268 s in an earlier
control to 1541 s under contention. Repeat paired measurements before
promoting the change. No speedup established.
