# Sharing prediction errors

Build with `bash core/build.sh`. Run `python3 minarc.py compress input output.min --residual`. The standard test and decompress commands recognize both versions. The original encoding remains the default.

## Decision rule

Keep each ordinary General member and try two alternatives. Compare their complete lengths including tags, keeping General on ties. Use the same 48-byte header and 40-byte frame. Change the file magic to MNA2 only if at least one alternative wins. MNA2 permits a mix of existing members and these two new types. Older readers need an upgrade.

* E carries one arithmetic stream with the same termination as core/codec.h. The [native model](../core/errors.cpp) predicts bits from byte histories up to length 16 and the current byte prefix. It sends a one for a mistaken prediction. Two tables estimate error frequencies across different histories, first by bit position, confidence and five recent outcomes, then by deepest active context, confidence and two recent outcomes. Each adjustment uses eight pseudo-observations at the preceding estimate. All state resets per member. The decoder learns from reconstructed bits. No trained tables are transmitted.
* T carries a [binary tree](../template_codec.py). S splits at the output midpoint and carries a little-endian 32-bit left payload length. Splits are allowed from 65,536 bytes. L, B and Z encode the full node as literal, bzip2 or zlib. P and X carry a one-byte log2 row width from 3 to 8. Store the first byte of every row as its seed. Form the remaining columns in order by XOR with each seed, skipping missing cells in the last row. P sends seeds, one modal error per column and increasing patches of a little-endian 32-bit column-major index and replacement error. X sends seeds and all error columns in a single zlib stream.

## Proof scope

[Template.lean](Template.lean) proves cell inversion, optimal modal choices with five-byte patches and fixed row seeds, the minimum over recursive midpoint partitions given each local minimum, and the outer minimum with tags. The arithmetic lemmas cover bit inversion, probability bounds and the exact threshold for increasing an estimate. They do not verify the native implementation or claim that adaptive calibration always wins. The minimum is relative to the tested alternatives. In particular E and General compete at the member root only. The V1 shortest program solver is independent.

## Measurements

Replay with `python3 residual_bench.py /path/to/enwik9` using the uncompressed corpus. [Results](../evidence/residual.jsonl) cover six independent 262,144-byte inputs. The first three offsets were used for development and the final three for evaluation after freezing settings. Each candidate pays for framing. The common installed decoder is excluded. CPU seconds are single runs including subprocesses. Verification used byte comparisons for new archives and digest checks for the originals.

| Samples | General bytes | Residual bytes | Reduction |
| --- | ---: | ---: | ---: |
| Development | 193,405 | 173,406 | 10.34% |
| Held out | 250,655 | 230,130 | 8.19% |
| All six | 444,060 | 403,536 | 9.13% |

E (hex 45) won all six. The best T on each was bzip2. The uncalibrated estimate measures the same context coder with both error tables bypassed, plus hypothetical framing. It is a size diagnostic only. Total encode CPU rose from 25.87 to 35.86 seconds. General verification took 7.91 seconds and new decompression 5.69 seconds. The structured 32 KiB fixture in test_template.py went from 15,831 to 671 bytes using P. These small independent samples do not establish a gain on full enwik9 or at larger chunk sizes.

The experiment builds on MinArc's MDL comparisons, prediction by partial matching, adaptive probability maps in PAQ and CMIX, arithmetic coding, bzip2 and zlib. See [credits](../RESEARCH.md).
