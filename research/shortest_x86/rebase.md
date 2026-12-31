# Shared address prediction for Calgary obj2

The earlier operand experiment shared probability mixing but used separate
rules for frame size, slot residue, relative addresses and branches.
This experiment shares one history search, one base adjustment and one
bit extractor. It reuses the latest non-overlapping operand for the same
aligned opcode. The base is zero for frame references and jump slots,
and the operand position for PC references and word branches. Matching
an aligned word is a heuristic. Arithmetic coding still carries the truth.

Run python3 rebase.py NEW_DIR FORK_CACHE B0 CALGARY with the prerequisites
from operands.md. The cached full-corpus forecast is used instead of
reading CALGARY directly. Each screen decodes all decisions. Only the
smallest stream per mixer is linked. Mask 1 weights predictions by
p(1-p) and mask 2 interpolates directly. Shift k scales by 2^-k.
See rebase.json for screen sizes, executable components and measured CPU
including compilation, encoding, interval checks and packaging. This
excludes historical caches, proof checking and standalone execution.
Lean checks the shared base algebra and bounds on the first mixer.
