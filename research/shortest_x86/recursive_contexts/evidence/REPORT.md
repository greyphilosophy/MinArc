# MinArc Calgary 572801 • standalone replay passed

The unmodified 572,801-byte Linux x86-64 executable reproduced exactly 3,141,622 bytes, with zero stderr bytes, no extra files and exit code zero. The verifier checked the complete concatenation and each of the 14 manifest slices byte for byte. The manifest specifies the order. No filenames or archive metadata are part of the output.

- ELF SHA-256 `68fcdbfbb2383e93c0b53037543c5cc92a288c0df163b0606d5a2ec036da6244`
- Output SHA-256 `3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`
- Processor INTEL(R) XEON(R) PLATINUM 8573C
- Peak decoder RSS 757,656 KiB
- Decoder elapsed 3084.890 seconds
- Complete benchmark elapsed 3087.024 seconds

## Successful run

| Phase | User s | System s | CPU s |
|---|---:|---:|---:|
| decoder | 1837.112766 | 26.611578 | 1863.724344 |
| setup | 0.383488 | 0.222252 | 0.605740 |
| capture | 0.158768 | 0.039465 | 0.198233 |
| comparison | 0.074237 | 0.000000 | 0.074237 |
| Remaining verifier startup, receipt and shutdown | 0.054192 | 0.000000 | 0.054192 |
| Successful benchmark total | 1837.783451 | 26.873295 | 1864.656746 |

The outer resource meter measures the entire verifier process and its waited-for children, including interpreter initialization, reference reads, hashing, output capture, progress sampling, writing the raw result, comparison and receipt generation. The decoder row is the executable alone, including its inner program. All rows above the total are components. CPU and elapsed times differ because the machine is shared. Meter bootstrap and report packaging are outside the benchmark.

## Cumulative accounting

| Phase | User s | System s | CPU s |
|---|---:|---:|---:|
| check | 3.498316 | 5.943281 | 9.441597 |
| search | 1108.827380 | 132.065594 | 1240.892974 |
| outer | 100.871983 | 29.215677 | 130.087660 |
| proof | 8.710108 | 1.326291 | 10.036399 |
| joint | 15.108075 | 1.559824 | 16.667899 |
| sanitize | 3.910183 | 10.077855 | 13.988038 |
| d16b4r3.check | 283.070972 | 8.069020 | 291.139992 |
| standalone | 1322.878810 | 14.684483 | 1337.563293 |

The historical check, search, outer builds, proofs, sanitization, assisted check and timed-out standalone attempt sum to 3049.817852 CPU seconds. Adding the successful run gives **4914.474598 CPU seconds**. Both standalone attempts on the same 572,801-byte executable cost 3202.220039 CPU seconds combined. Historical entries are included for accounting only. They are separate from the successful run.

A different 572,822-byte intermediate executable had consumed at least 1,349.4 CPU seconds at its last sample before cancellation. Including that sample brings the lower bound to 6263.874598 CPU seconds. A precise lifetime total is unavailable because historical trace generation, development and an interrupted pilot were outside those phase measurements. The new result establishes standalone attainment for the prior 63-build ledger. It makes no broader optimality claim.

## Reproduce

Use a fresh writable directory with Python 3 on Linux x86-64 supporting POPCNT, memfd_create and execveat. Provide the executable and original Calgary files separately.

    python3 /path/to/recursive_contexts/meter.py /path/to/MinArc-Calgary-572801.run /path/to/calgary

The five-minute communicate timeout only samples CPU usage and resumes waiting. There is no overall replay cutoff. The executable runs alone in a temporary working directory with an empty environment, stdin connected to the null device and other inherited descriptors closed.

## Output slices

| File | Offset | Bytes | Match |
|---|---:|---:|---|
| bib | 0 | 111261 | True |
| book1 | 111261 | 768771 | True |
| book2 | 880032 | 610856 | True |
| geo | 1490888 | 102400 | True |
| news | 1593288 | 377109 | True |
| obj1 | 1970397 | 21504 | True |
| obj2 | 1991901 | 246814 | True |
| paper1 | 2238715 | 53161 | True |
| paper2 | 2291876 | 82199 | True |
| pic | 2374075 | 513216 | True |
| progc | 2887291 | 39611 | True |
| progl | 2926902 | 71646 | True |
| progp | 2998548 | 49379 | True |
| trans | 3047927 | 93695 | True |
