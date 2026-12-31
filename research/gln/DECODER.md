# Compact switching decoder search

The smallest measured Calgary image is **631,641 bytes**. Mask 22 selects
the transported difference, divisor count and Frobenius contexts. It saves
545 bytes against the previous [32-mask winner](SWITCH.md) and 695 bytes
against the original 632,336-byte compact switching control. The closest
competitor, mask 7, uses 631,646 bytes. This is a result on the development
corpus and a finite decoder menu.

## Reproduce

Use Linux x86-64 with Python 3, GCC/G++ 14.2, GNU ld, zlib development
headers and Lean 4.19.0. Follow the [manifest join](README.md) to produce
the single file `solid`. Use a fresh output path and an executable temporary
directory with sufficient space. These commands build and execute local
binaries. Use trusted inputs only.

```sh
python3 minarc.py gln solid restore.run --decoder --jobs 3 --replay-all > prices.json
./restore.run > recovered
cmp solid recovered
python3 -m research.gln.decoder_price prices.json
python3 -m research.gln.test_decoder
```

The regular switching search remains available with `--switch`. The decoder
search fits the same base, considers all five switching widths per mask
and builds six readers per mask on its smallest arithmetic stream. A tie
retains the earliest option. The CLI always checks the 32 compressed
streams in lockstep and independently runs at least the empty, full and
winning masks, deduplicated. Use `--replay-all` for standalone recovery
of every selected reader. The regression test also exercises this mode
on an 8,320-byte mixed input. Parallelism applies to search and linking.
The CLI serializes standalone recovery.

## Six reader profiles

1. **Stock** keeps the existing OCSW reader, grid byte and embedded tables.
2. **Fixed** selects the region width at compile time, removes its byte,
   extracts two-bit guidance directly and discards unused linker sections.
3. **Single** also shares the guided score between both predictors,
   evaluates only the selected temperature forecast and counts set bits
   in a byte using two nibble lookups.
4. **Sieve** also regenerates active divisor and Eisenstein tables in
   zero-initialized storage. Each divisor from 1 to 256 contributes one
   or 240 times its cube to each multiple, reduced modulo 256.
5. **Compact** adds GCC `-fno-tree-loop-im -fno-ipa-cp` to Sieve.
6. **Layout** instead adds `-fno-tree-loop-im -fno-guess-branch-probability`
   to Sieve.

All profiles keep the check for redundant switches, bounds checks,
termination checks, zero padding and non-executable stack. No additional
CPU instruction set is required. Compact won for all 32 masks on this
toolchain. Compiler flag results can change across releases.

## How the winner changed

| Mask 22 build | Payload bytes | Reader bytes | ELF bytes | Saved at this step |
|---|---:|---:|---:|---:|
| Stock | 622,410 | 10,004 | 632,414 | 0 |
| Fixed | 622,409 | 9,856 | 632,265 | 149 |
| Single | 622,409 | 9,632 | 632,041 | 224 |
| Sieve | 622,409 | 9,392 | 631,801 | 240 |
| Compact | 622,409 | 9,232 | 631,641 | 160 |
| Layout, alternative to Compact | 622,409 | 9,280 | 631,689 | 112 vs Sieve |

Mask 19 formerly won at 632,186 bytes and reaches 631,669 with the
new decoder. Mask 22's arithmetic stream is 60 bytes shorter than mask
19's. Its optimized reader costs 32 bytes more, leaving a net 28-byte
advantage. The compiler and the table generator both matter to this
ranking.

The mask 22 stream has 4,977,732 arithmetic renormalization bits, 269
selector bits and 384 closing bits for 192 intervals. A 32-bit lookahead
guard and 7 zero padding bits bring the stream to 622,303 bytes. The
10 fitted bytes and 96 packed guidance bytes give 622,409 embedded bytes.
The 16,384-byte region width is compiled in. The 9,232-byte reader
includes 232 bytes of ELF and program headers plus 9,000 bytes of code,
constants, alignment and static support. The complete executable needs
no external model, certificate or library to reconstruct the concatenated
stream. File names, boundaries and checksums are external audit information.

## Certificate scope

[Decoder.lean](Decoder.lean) covers removal of the grid byte, direct
guidance addressing, single-forecast equivalence, the two-nibble population
count, the divisor visitation rule, low-byte coefficient accumulation
and price accounting. The generated certificate checks the selected
grid against five byte prices per mask, coverage of all 32 Boolean
subsets and six profiles, each recorded decomposition and attainment
of the minimum. It relies on the measured reader sizes and stream bit
counts. It does not certify the compiler, the machine code, other widths
with separately specialized code, or global compression optimality.

The [raw record](decoder-calgary.json) includes every offer and SHA-256,
all 160 grid measurements, and the CPU and wall measurements. Calgary
is the 3,141,622-byte stream in [manifest](../calgary.sha256) order.
Input SHA-256 is
`3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`.
Winning image SHA-256 is
`f6ffde421f551ed7d1fe75003e032c8616ba74efabd3a304d8d73b165cb9909e`.

## Full-corpus verification and CPU

All 32 selected images ran separately on Linux x86-64 with no arguments,
an empty environment and no input. All 32 stdout streams matched the
original bytes. All 448 file comparisons passed, including the SHA-256
checks at each manifest boundary and the exact total length.

The measured run overlapped fresh training with linking on the previous
identical streams. The training pass reproduced all 32 streams, all five
grid logs per mask, the metadata and Lean-generated tables exactly.
We checked every retained ELF for the complete freshly reproduced payload.
Each stock build also matched its previous ELF hash. The CLI performs
the stages in sequence and additionally replays all intervals in lockstep.

| Full Calgary stage | CPU seconds |
|---|---:|
| Shared training, coefficient generation, compiler and all grid searches | 613.881 |
| All 192 reader builds, including selection | 299.223 |
| Clean Lean audit including dependencies | 44.109 |
| 32 successful full standalone extractions | 4857.427 |
| **Successful stages** | **5814.640** |
| 9 interrupted extraction attempts | 894.425 |
| **Including retries** | **6709.065** |

Times are user plus system CPU on a shared Intel Xeon Platinum 8573C,
GCC/G++ 14.2.0. Three workers were used for the searches and builds.
Concurrent extraction was reduced to one executable at a time after
memory pressure and SIGKILLs. The record lists the failed attempts.
The winning executable used 707,840 KiB peak RSS.
CPU times vary with other work on the host. Each standalone timing covers
running the executable and writing stdout. External comparisons, development
probes, the small regression test and orchestration outside the measured
stages are excluded. The overall search times include their own I/O,
so the per-mask timings below are breakdowns, not additional charges.

## All subsets

For context bits see the [mask table](SWITCH.md). Search is the five-grid
arithmetic pass, build sums six reader profiles, and decode measures one
successful standalone run. All sizes are bytes. The stock column includes
the grid ID. The optimized payload omits it.

| Mask | Stock ELF | Payload | Reader | Best ELF | Saved | Search CPU s | Build CPU s | Decode CPU s |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 632,336 | 623,067 | 8,800 | 631,867 | 469 | 18.220 | 6.629 | 345.844 |
| 1 | 632,449 | 622,844 | 8,976 | 631,820 | 629 | 16.982 | 5.658 | 147.977 |
| 2 | 632,262 | 622,657 | 8,992 | 631,649 | 613 | 17.270 | 5.714 | 132.271 |
| 3 | 632,310 | 622,513 | 9,248 | 631,761 | 549 | 14.233 | 7.623 | 161.255 |
| 4 | 632,707 | 622,830 | 9,024 | 631,854 | 853 | 12.738 | 4.563 | 158.896 |
| 5 | 632,725 | 622,656 | 9,280 | 631,936 | 789 | 14.924 | 4.774 | 147.204 |
| 6 | 632,565 | 622,496 | 9,232 | 631,728 | 837 | 11.267 | 4.612 | 188.027 |
| 7 | 632,403 | 622,398 | 9,248 | 631,646 | 757 | 11.904 | 9.699 | 149.077 |
| 8 | 632,704 | 622,827 | 9,040 | 631,867 | 837 | 12.275 | 5.097 | 132.746 |
| 9 | 632,744 | 622,675 | 9,296 | 631,971 | 773 | 13.241 | 8.275 | 127.227 |
| 10 | 632,596 | 622,495 | 9,248 | 631,743 | 853 | 11.948 | 7.982 | 131.513 |
| 11 | 632,425 | 622,420 | 9,248 | 631,668 | 757 | 13.937 | 9.016 | 174.305 |
| 12 | 632,994 | 622,669 | 9,296 | 631,965 | 1,029 | 14.841 | 9.813 | 140.649 |
| 13 | 632,824 | 622,563 | 9,232 | 631,795 | 1,029 | 12.119 | 10.823 | 154.089 |
| 14 | 632,668 | 622,407 | 9,248 | 631,655 | 1,013 | 11.414 | 10.420 | 158.793 |
| 15 | 632,669 | 622,376 | 9,280 | 631,656 | 1,013 | 13.102 | 10.877 | 142.163 |
| 16 | 632,438 | 622,865 | 8,992 | 631,857 | 581 | 15.500 | 11.015 | 167.201 |
| 17 | 632,515 | 622,734 | 9,200 | 631,934 | 581 | 12.980 | 11.024 | 149.761 |
| 18 | 632,319 | 622,522 | 9,200 | 631,722 | 597 | 15.523 | 11.315 | 202.375 |
| 19 | 632,186 | 622,469 | 9,200 | 631,669 | 517 | 18.499 | 8.144 | 125.423 |
| 20 | 632,749 | 622,680 | 9,280 | 631,960 | 789 | 11.459 | 11.439 | 131.356 |
| 21 | 632,569 | 622,596 | 9,216 | 631,812 | 757 | 16.803 | 9.775 | 119.391 |
| 22 | 632,414 | 622,409 | 9,232 | 631,641 | 773 | 18.338 | 10.753 | 148.310 |
| 23 | 632,499 | 622,398 | 9,264 | 631,662 | 837 | 16.503 | 11.452 | 131.956 |
| 24 | 632,754 | 622,685 | 9,296 | 631,981 | 773 | 15.091 | 12.606 | 129.063 |
| 25 | 632,631 | 622,626 | 9,248 | 631,874 | 757 | 14.451 | 14.267 | 132.823 |
| 26 | 632,424 | 622,419 | 9,248 | 631,667 | 757 | 14.292 | 10.482 | 120.977 |
| 27 | 632,533 | 622,432 | 9,264 | 631,696 | 837 | 8.747 | 12.365 | 167.010 |
| 28 | 632,837 | 622,576 | 9,248 | 631,824 | 1,013 | 7.963 | 12.224 | 130.649 |
| 29 | 632,854 | 622,561 | 9,280 | 631,841 | 1,013 | 8.853 | 10.124 | 143.368 |
| 30 | 632,670 | 622,377 | 9,280 | 631,657 | 1,013 | 7.660 | 10.324 | 123.811 |
| 31 | 632,756 | 622,431 | 9,312 | 631,743 | 1,013 | 7.929 | 9.886 | 141.917 |
