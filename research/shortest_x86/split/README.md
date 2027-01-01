# Calgary file attribution

Run `python3 -m optimization.x86 calgary-split` to audit and rank the observed
payload gaps. Positive values mean MinArc spends more bytes. Try obj2 and
book1 first. A proposed specialization must still beat the entire old ELF
after charging its reader, selector, framing and effects on later files.
This report changes no compression default.

## Measured bytes

Fresh and warm use identical arithmetic termination. Joint includes side
data. ELF includes the individual reader. Asterisks mark forum estimates.

| File | Joint | Forum minimum | Gap | Warm | Fresh | ELF |
|---|---:|---:|---:|---:|---:|---:|
| obj2 | 42,661 | 33,555 | 9,106 | 42,660 | 42,816 | 123,736 |
| book1 | 181,299 | 172,353 | 8,946 | 179,481 | 179,481 | 262,216 |
| geo | 42,267 | 37,509 | 4,758 | 42,267 | 42,267 | 123,184 |
| news | 78,875 | 74,769* | 4,106 | 78,419 | 84,605 | 165,984 |
| pic | 18,249 | 14,664 | 3,585 | 18,249 | 18,249 | 99,168 |
| book2 | 111,107 | 108,636 | 2,471 | 108,983 | 112,653 | 195,696 |
| obj1 | 7,260 | 6,047 | 1,213 | 7,260 | 7,354 | 88,280 |
| progl | 9,162 | 8,445* | 717 | 9,163 | 10,019 | 90,944 |
| paper1 | 9,833 | 9,122 | 711 | 9,775 | 12,319 | 93,304 |
| bib | 17,715 | 17,096 | 619 | 17,716 | 20,135 | 101,056 |
| trans | 9,650 | 9,119* | 531 | 9,651 | 11,313 | 92,232 |
| progc | 7,898 | 7,408* | 490 | 7,897 | 9,073 | 89,992 |
| progp | 6,395 | 5,916* | 479 | 6,396 | 6,751 | 87,672 |
| paper2 | 15,720 | 15,359 | 361 | 15,607 | 19,208 | 100,248 |

Fresh prediction costs 22,719 additional bytes. The 14 standalone readers
total 1,713,712 bytes. The two largest payload gaps sum to 18,052 bytes.

## Accounting

The inheritance experiment's one-bank keep policy, columns, key 87, is the
569,139-byte control. Its neural arithmetic stream is 493,002 bytes. Charge
each whole byte to the file that emits it, including pending carry bits,
and charge final termination to obj2. The last 246,814 bytes of transformed
obj2 follow a one-byte mode prefix. Its 8,064 implied bits cost no arithmetic
symbols. Re-encoding all decisions must reproduce the original main stream.
The side column charges actual bytes consumed, including the five initial
range bytes on book1. Small boundary shifts are convention-dependent.

The 4,573 side bytes, 42,267 geo bytes and 18,249 raster bytes bring total
logical payload to 558,091. The 14,768-byte packed region includes the first
4,800 geo bytes. Count its residual 9,968 once plus 1,080 framing bytes.
This is an allocation convention. The reader's separate packed size cannot
be inferred by subtracting raw geo bytes. Four trailing zero bytes used by
the inner raster reader are covered by the fixed charge.

For each neural file, restart only the arithmetic interval over the warm
forecasts, then repeat with a fresh predictor at the same file ID. The
difference between these two terminated streams isolates prediction history
from arithmetic carry. Forecast outcomes come from the pinned trace. The
fresh predictor recomputes all inputs and updates from those outcomes.
The original text transform is fixed. The line-break range stream is cut
at actual byte boundaries, paying for its range and code registers.
Geo and pic already have separate models. Their streams are extracted
directly and replayed without the other files.

Each isolated Linux x86-64 ELF contains the complete uncompressed diagnostic
reader, an 11-byte header (file ID, side length and two U32 registers),
side fragment, stream and four lookahead bytes except for geo. All linker padding and ELF
metadata count. Reader cost is ELF minus header and stream fields in the
receipt, where header includes the fragment and main includes lookahead.
These builds use the same models but a different wrapper and compiler
optimization level. Comparing their total to the packed joint ELF would
confound packaging with learning. The diagnostic encoder is never included
in the reader. Timings are wall seconds under concurrent load for cold
forecast generation and standalone execution, excluding linking and offline
repricing. Zero forecast time denotes reuse of a dedicated stream.

## External observations

The [Calgary challenge thread](https://encode.su/threads/4634-Calgary-challenge)
and [page two](https://encode.su/threads/4634-Calgary-challenge/page2)
contain iczelia's four revisions identified here by reported data totals,
plus PAQ8L -7 and PAQ8PX v218. These are reported prices, not independent
reproductions or a claim of exhaustive coverage. A tilde in forum.csv
preserves an estimate. Five such rows affect the best-by-file comparison.
The 533,119 table's rows sum to 533,116. Retain the printed cells. The
538,751 table's printed components also differ from its stated total by
three bytes. Neither discrepancy affects the lowest prices.

The 523,936 revision reports 15,527 decoder and 29 framing bytes, for
539,492 overall. Its payload advantage is 34,155 bytes, reduced by MinArc's
4,508-byte shared-cost advantage to 29,647. The per-file minima instead
sum to 519,998. Their 38,093-byte gap mixes incompatible readers. It is
a prioritization heuristic, not a guaranteed saving, achievable archive or
comparison to a later record. Lean proves accounting and ranking on the
transcribed integers. Compilation, timings, reported estimates and recovery
are empirical.

## Reproduce

Use GCC 14.2 on x86-64 Linux. ROOT is the private output of the
[inheritance benchmark](../inheritance/README.md), containing single_keep
and single_keep-keys. WORK must be new. CAL contains the manifest originals.

```bash
python3 -m optimization.x86 calgary-split bench "$ROOT" "$WORK" "$CAL" prepare joint compile
for i in {0..11}; do
  python3 -m optimization.x86 calgary-split bench "$ROOT" "$WORK" "$CAL" "$i" "decode$i"
done
python3 -m optimization.x86 calgary-split bench "$ROOT" "$WORK" "$CAL" 12 13
cp "$ROOT/single_keep-keys/winner.run" "$WORK/winner"
chmod +x "$WORK/winner"
mkdir "$WORK/empty"
(cd "$WORK/empty" && env -i ../winner </dev/null >../recovered)
python3 -m optimization.x86 calgary-split record "$WORK" "$WORK/recovered" "$WORK/winner"
```

Use trusted build inputs only. Record updates the local evidence and Lean
witness. Keep all executables, generated decoder inputs and corpora local.
