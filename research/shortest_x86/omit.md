# Omission of compiler and linker fields in Calgary obj2

Run python3 omit.py NEW_DIR FORK_CACHE B0 CALGARY using the fork experiment's
cache including jump/check3/image. Run lean Omit.lean and python3 -m unittest
test_omit. This is a regression benchmark for a fixed input and toolchain.

Mask 1 reconstructs the 13 segment headers' offset/count pairs from earlier
CODE 0 slot IDs. Mask 2 implies bits 010 at the end of the operand after
7,970 aligned 4E AD matches. This is an observed invariant of the pinned
bytes, including any accidental pattern matches. It is not an ISA rule.
Mask 3 combines them. Other decisions retain the existing predictor.
All masks check the actual labels and independently interval-decode
18,022,496 decisions, then package and check the inner loader handoff.
The winning cached reader is separately compared to the whole corpus.

The Lean proof assumes checked labels and slot bounds, proves the arithmetic
and abstract training step, and compares the four supplied linked prices.
It does not prove the compiler, executable or cached trace. Timings in
omit.json cover the three builds, interval checks, packaging and separate
cached winner replay. Cache creation, prior baseline builds, development,
proof checks and fresh standalone execution are excluded.
