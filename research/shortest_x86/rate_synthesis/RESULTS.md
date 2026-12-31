# Calgary results

**572,656 bytes** on 3,141,622 bytes of Calgary, or 1.45824291 bits per byte. The unmodified standalone Linux x86-64 executable exited with status zero. Its output matched each of the 14 source files and their concatenation. The instrumented check also verified every one of the 18,022,496 arithmetic decisions.

Control ELF SHA-256 `65df374b44e096adeef5de080cd5f7e80ffd280674f15429f01a448c3e672b71`

Winning ELF SHA-256 `57507872ea91f09586b05d47724cb08b423c025a8358972f19c6766674ec0bed`

Output SHA-256 `3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`

## File sizes

| ID | Candidate | Main | Packed reader and seismic header | Whole ELF | Saved vs control |
|---:|---|---:|---:|---:|---:|
| 0 | base | 497,026 | 12,901 | 572,771 | +0 |
| 1 | rows20 | 496,951 | 12,943 | 572,738 | +33 |
| 2 | both32 | 496,887 | 12,971 | 572,702 | +69 |
| 3 | columns48 | 497,006 | 12,936 | 572,786 | -15 |
| 4 | prune | 497,115 | 12,908 | 572,867 | -96 |
| 5 | both20 | 496,950 | 12,964 | 572,758 | +13 |
| 6 | rows40 | 496,947 | 12,940 | 572,731 | +40 |
| 7 | tierows20 | 496,944 | 12,934 | 572,722 | +49 |
| 8 | tiematrix2 | 496,835 | 12,977 | 572,656 | +115 |
| 9 | tiematrix4 | 496,900 | 12,969 | 572,713 | +58 |
| 10 | tierows12 | 497,051 | 12,924 | 572,819 | -48 |

Each row includes 1,086 loader bytes (232 ELF and program headers, 704 instructions, 50 constants and name, 100 mask description), plus 37,781 seismic sample bytes, 5,702 side bytes and 18,275 image bytes. The 4,800 seismic header bytes are compressed with the inner program. All termination and padding is included. A raw 34-byte assignment table lives inside the packed reader. Its net effect, together with the constants, code and changes in compression, is already charged by measuring that reader.

The rows and columns families tie multipliers over each context or feature. The both32 and both20 models multiply those row and feature factors. The prune variant removes two rows assigned zero updates, including their contributions to the score. The tierows and tiematrix families share two multipliers across contexts or all individual connections respectively. The number on a tied candidate is the penalty H before fixed-point scaling. See fit.py and palette.py for the exact offers. All settings are Calgary-tuned. No transfer to a different corpus is claimed.

## What the derivative predicted

A separate tangent sweep checked a non-separable direction. Its directional derivative was -2716.1776899592 bits against -2716.1776899541 from the reverse gradient, an absolute difference of 5.09e-09. This checks the internal algebra under a common local slope model. It does not predict the finite change exactly.

The first-order change for the winning group assignment predicted 310.7 fewer main bytes. The complete encoder saved 191. After paying 76 extra bytes for the packed reader, the executable saved 115 bytes. Removing the two zero-rate rows in the prune proposal yielded an executable 96 bytes larger than control. This illustrates why we still re-encode the proposed designs.

## Timings

| Stage | CPU seconds | Elapsed seconds |
|---|---:|---:|
| Forecast pass on earlier checkpoint (preliminary) | 49.910 | 111.848 |
| Control forecast pass | 42.565 | 88.122 |
| Reverse pass | 68.004 | 155.823 |
| Forward directional check | 157.621 | 400.518 |
| Control rebuild | 60.904 | 131.198 |
| Six independent and factored settings | 374.608 | 391.025 |
| Four two-rate settings | 255.781 | 395.120 |
| Control trace-assisted rebuild and check | 385.139 | 757.727 |
| Winner trace-assisted rebuild and check | 327.457 | 496.834 |
| Ledger audit and Lean | 97.071 | 166.338 |
| Standalone winner and comparison | 2,226.837 | 2,855.474 |
| **Total** | **4,045.899** | Overlapping phases |

The unmodified executable alone consumed 2,226.545 CPU seconds, 2,855.057 seconds elapsed and 757,656 KiB peak resident memory. The CPU is a virtualized Intel Xeon Platinum 8573C. Other processes shared the machine. No speedup is inferred.

CPU is user plus system, including child processes and losing proposals within the measured stages. Elapsed times overlap. This is a checkpoint experiment using previously captured forecasts. The first standalone attempt ended with SIGKILL after approximately 49 minutes elapsed amid memory pressure. Its CPU time was unavailable and is excluded. Only the successful standalone retry counts in the total. The totals also exclude earlier checkpoint construction, cached trace production, the historical control replay, pilot compiler checks, development, small unit tests, interpreter startup outside the timers, writing final receipts, packaging and transfer. The timing table is not a cold compression estimate.

The prior unmodified control run is recorded in newer/verified.json. The matching executable was rebuilt byte for byte. This run verified the control with instrumented reconstruction and verified the winner both with instrumentation and as a standalone program. Each of the eleven builds passed the independent interval readback and post-exec inner image checks.
