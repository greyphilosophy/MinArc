# Calgary verification for weighted masks

Add the opt-in weighted-masks frontier command. Search 1,049,601 scale and residual programs, price shared machine code and admissible token spellings, and prove a matching relaxed lower bound in Lean. Saves six bytes over #78. See synth/README.md and synth/search.json for scope, byte ledger and candidate hash.

### Review and full Calgary evidence

Lean 4.19 with warnings as errors passed. Three local tests passed. Regeneration reproduced the exact image. Independent forward enumeration gave the same lower bound and independent mask readers matched all 32 masks. Both hosted checks passed.

Verified by composition with #78. Executed both loaders under Linux x86-64 with empty environment. Compared the actual 587167-byte memfd images byte for byte at handoff, identical argv m, no early stdout. Both SHA-256 ccf2a821d0654b3fcd5089df818aee6ac2a10d9a6c13362db8fdeeb8dc513d36. Compared supplied control to #78's saved executable and checked its completed native receipt against all 14 Calgary members in round15.json. 3141622 bytes, SHA-256 3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124.

### CPU seconds and limitations

Incremental search 1.756354 CPU, 1.762484 wall. Final Lean invocation 11.426 CPU. Independent forward check 0.395 CPU. Separate two-handoff harness 6.490 CPU including children. Reference #78 completed in 958.605203 CPU, 998.915 wall, 757912 KiB peak. That timing belongs to the control only. Three attempts at fresh complete native timing of this new image ended with SIGKILL before any output. First CPU unknown, second 777.171471 CPU / 842.000 wall, third 1147.433130 CPU / 1161.735 wall. No claim of a successful fresh standalone timing. Costs exclude prior training, development and hosted CI. No default path changes.
