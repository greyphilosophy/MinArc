# Character filters and shared corrections

Use `python3 research/shortest_x86/frontier_cli.py orbit-filters audit`.
As with orbit-grid, use bench, build or native with a new output directory,
seed, Calgary directory and signal cache to repeat the private-input work.
These experimental candidates are opt-in. The benchmark extends the
coefficient-2, depth-3 control. It leaves the base neural predictor,
including its other history and error features, intact.

## What the L-series contribute

For q = 3 or 4 use the real nonprincipal character chi with values +1 at
residue 1, −1 at q−1 and zero elsewhere. At s = 1 take a finite prefix
of the coefficients chi(n)/n, multiply by the previous bit at lag n
(encoded as ±1), and sum. These are filters based on Dirichlet L-series
coefficients. No analytic continuation or infinite-series evaluation is
required. The correction row is 1 when the absolute value exceeds 1
and 0 otherwise. The cross4 model combines this flag and the orbit row.

| Modulus | Nonzero lags | Exact scaled taps | Scale |
| --- | --- | --- | ---: |
| 3 | 1, 2, 4, 5 | 20, −10, 5, −4 | 20 |
| 4 | 1, 3, 5, 7 | 105, −35, 21, −15 | 105 |

The dominant first term means that the flag tests whether the tail
reinforces that term. The mod-3 tail has sign opposite the second bit
because 10 > 5 + 4. Its compact form is XOR of the latest two bits.
For mod 4, the lag-three contribution of magnitude 35 can be overturned
only if both smaller taps oppose it (21 + 15 = 36). The compact form
uses just this exception. Character.lean proves these identities for
all sign choices, multiplicativity and periodicity, and also proves
that the mod-3 identity holds when sampling at arbitrary strides. Lag
variants compare the latest decoded bit with one 2, 4, 8 or 16 steps
earlier. No history beyond these two bits is needed for that test.

As an applicability example, a repeating 011 stream after its first two
bits follows the mod-3 XOR flag exactly. An illustrative predictor that
assigns probability 3/4 to its flag covers one extra byte of overhead
after 16 hits and no misses but cannot cover two. Balanced hits and misses
never cover positive overhead in that model. This is a likelihood test
against fair bits. The actual neural learner uses the flag as a row
index and requires exact executable pricing.

## Other comparisons

The direct model uses the second orbit point's radius. The first two
steps always run and the third cannot change the selected row. Lean
proves the row mapping on the input disk. The simple comparisons use
one row, the newest one to three bits, or the last prediction error.
The rate variants replace the bank and its pointer with a single
16-float array and vary the update factor from 1/1024 to 5/1024.
The row-erasure lemma preserves the active state for any deterministic
update. The 448 bytes of eliminated unused float storage are runtime
state and do not enter the executable charge.

The audit checks equal forecasts, groups and stream sizes for the loop
and direct form, both character implementations for each modulus, and
the five matched shared-row rates. The bank variants keep the original
array at rates 1 through 7 over 1024, with single denoting 4/1024. Each implementation was compiled and priced
independently. Extra stride and learning-rate comparisons were chosen
after earlier measurements. The certificate covers all listed cells,
with no inference about unmeasured possibilities.


## Full Calgary

Each row gives the minimum of both orientations and keys 0 and 87.
The packed cost includes reader constants and the first 4,800 geo
bytes. Add 37,467 remaining geo, 4,573 side, 18,249 raster and 1,080
framing bytes exactly once. There is no extra selector or parameter
stream. The learner still computes 16 hidden outputs with one active
correction row in the winning configuration.

| Name | Main | Packed | ELF | vs. a2d3 |
| --- | ---: | ---: | ---: | ---: |
| a2d3 | 492996 | 14804 | 569169 | +0 |
| direct | 492996 | 14817 | 569182 | +13 |
| chi4 | 493013 | 14805 | 569187 | +18 |
| chi3 | 493014 | 14797 | 569180 | +11 |
| cross4 | 493015 | 14876 | 569260 | +91 |
| recent | 493011 | 14766 | 569146 | -23 |
| xor3 | 493014 | 14788 | 569171 | +2 |
| xor4 | 493013 | 14799 | 569181 | +12 |
| lag2 | 493008 | 14787 | 569164 | -5 |
| lag4 | 493016 | 14792 | 569177 | +8 |
| lag8 | 493007 | 14787 | 569163 | -6 |
| lag16 | 493009 | 14787 | 569165 | -4 |
| single | 493002 | 14768 | 569139 | -30 |
| pair | 493025 | 14780 | 569174 | +5 |
| triple | 493043 | 14779 | 569191 | +22 |
| error | 493005 | 14768 | 569142 | -27 |
| rate1 | 493023 | 14793 | 569185 | +16 |
| rate2 | 493009 | 14797 | 569175 | +6 |
| rate3 | 493004 | 14796 | 569169 | +0 |
| rate4 | 493002 | 14794 | 569165 | -4 |
| rate5 | 493002 | 14797 | 569168 | -1 |
| bank1 | 493023 | 14778 | 569170 | +1 |
| bank2 | 493009 | 14769 | 569147 | -22 |
| bank3 | 493004 | 14770 | 569143 | -26 |
| bank5 | 493002 | 14770 | 569141 | -28 |
| bank6 | 493003 | 14770 | 569142 | -27 |
| bank7 | 493005 | 14769 | 569143 | -26 |

The winner uses columns and prefix key 87. The smallest character-based
variant is lag8, six bytes below the orbit control but 24 above single.
FilterPrices certifies the 108 measured layouts and proves the same
lower bound on the earlier 28 prices. Four overlap, leaving 132 distinct
layouts. The winning ELF saved 34 bytes against the original 569,173.

The 26 fresh full forecasts and repacks cost 12,916.954 CPU seconds.
The four a2d3 prices were reused from orbit-grid. Two separate standalone
replays recovered all 14 files, 3,141,622 bytes, with empty environments
and no input. Single used 1,730.547 CPU seconds, 1,740.169 wall seconds
and 798,916 KiB peak child RSS. Recent used 1,581.046 CPU seconds,
1,585.259 wall seconds and 798,912 KiB. This adds 16,228.547 benchmark
CPU seconds, excluding setup of shared inputs, proof work, tests and CI.
Runs overlapped. The timings do not establish comparative speed.
