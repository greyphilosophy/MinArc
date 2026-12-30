# Contributing to MinArc

Build with `bash core/build.sh` and run `python3 selftest.py`. For a bug fix, add a small reproducible case. For a format change, describe how existing archives will decode. Cite new research and identify the origin and license of any third-party code.

For compression changes, compare the same files on the same hardware before and after. Include text, binaries, mixed data, repetitive inputs and noise. Separate tuning files from held-out evaluation files. Report input hashes, compiler, thread count, chunk size, full archive bytes, encode and decode CPU and wall time, and peak memory. Verify each recovery byte for byte. Include any required side data and disclose shared decoder costs separately.

Keep corpora and private test inputs out of commits. Contributions are under the project’s MIT license.

## Compression non-regression

For every compression enhancement, start with a failing regression test. Preserve existing successful descriptions at their previous byte costs. Include a Lean proof that the new minimum cannot increase under the stated cost model, plus executable tests for new wins, ties, old wins, and exact recovery. Account for changed framing, model bytes and any selector. A different format with extra overhead needs an unchanged legacy option to establish the same guarantee. Keep runtime and decoder distribution measurements separate from archive bytes.
