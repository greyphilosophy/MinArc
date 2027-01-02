# Permanent network with temporary residual heads

Run from the repository root on Linux x86-64 with GCC 14.2, binutils
2.44 and Lean 4.19. Only run binaries built locally from trusted code.

    python -m research.shortest_x86.capacity.temporary /path/to/book1 --jobs 5
    python -m unittest research.shortest_x86.capacity.test_temporary

Plan fields are base, lifetime in quarters, auxiliary rate numerator over
512, and fold flag. Base 0 is four 64-wide experts at 2/64. Base 1 is
the differentiated 32×27 reader at 7/64 with mask 12. Each keeps learning
on the original bits from the first byte. Auxiliary linear experts share
the hidden representation. Each permanent expert gets two additional
output matrices routed by the previous byte's ASCII lowercase status.
They add to the permanent score before the logistic approximation.
Training uses the observed bit minus that corrected probability, while
the original learner continues to use its own uncorrected error.

The drop variant stops consulting and updating the auxiliary matrices.
The fold variant adds their unweighted mean into the permanent output
weights once, immediately before the first post-retirement prediction.
The always-on control never retires. No future byte chooses a route.
Only active computation shrinks. The zero-initialized data segment
retains the extra matrices for the life of the image.

Temporary.lean proves permanent-state independence before folding and
continuation after dropping, and a squared-distance identity for merging
equally weighted corrections. That objective differs from coding loss.
The driver checks all 30 plans and 90 ELF sizes using Lean. Stream sizes
include termination. Full sizes include code, headers, padding, routing,
initialization and scheduling for -Oz, then with -fno-tree-ter and
-fno-inline. RAM records the writable segment including output.
The best fixed, drop, fold and always-on executable per base is replayed
in an empty directory with empty environment and no input. Reported hashes
follow select() order. Measurements and machine behavior are external to
the proof. No claim extends beyond the enumerated plans and compiler.

## Raw book1 outcomes

| Permanent base | Policy | Retirement | Rate | Stream | Reader | ELF |
|---|---|---|---|---:|---:|---:|
| 4×64 | Fixed | — | — | 244286 | 1728 | 246014 |
| 4×64 | Drop | 1/2 | 4/512 | 244125 | 2128 | 246253 |
| 4×64 | Fold | 1/2 | 4/512 | 244054 | 2256 | 246310 |
| 4×64 | Always | — | 1/512 | 244162 | 2048 | 246210 |
| 32×27 | Fixed | — | — | 242654 | 1840 | 244494 |
| 32×27 | Drop | 3/4 | 4/512 | 242452 | 2208 | 244660 |
| 32×27 | Fold | 3/4 | 4/512 | 242440 | 2352 | 244792 |
| 32×27 | Always | — | 4/512 | 242364 | 2144 | 244508 |

The always-on 32×27 challenger needs at least 15 fewer bytes to win
strictly if predictions stay unchanged. The temporary drop challenger
needs 167. Both losses are specific to these implementations.
