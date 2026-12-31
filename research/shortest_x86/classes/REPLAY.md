# Replay costs on the 14-file Calgary checkpoint

Use the branches command with the pinned model and tape directory as before.
Then run from the repository root with a fresh work directory

    python3 -m research.shortest_x86.sharing.replay WORK CACHE BRANCH_WINNER CALGARY

The branch trace-only build drops the unobserved control coder. Normal
conditional runs still write the control. Both full forecast paths buffer
4096 events and flush the short tail. The exhaustive branch pass resumes
after arithmetic verification only for identical trace digest, main bytes
and four reader lookahead bytes. Every loader still runs to handoff.
Four loader prices share base and picture terms in independent 32-bit
lanes (software SIMD with carry checks). Learned weights remain separate.
Replay.lean proves the abstract transition, projection, key and lane laws
including the companion Guild pilot rules. It does not verify the compiler,
floating point predictor or Python implementation.

The 84-image BranchSearch certificate selects 571259 bytes. The 52-image
sharing/Ledger certificate selects 571239 bytes, also the minimum across
both lists including duplicates. We reused the measured lists, replayed
branch 10, regenerated all 18022496 forecasts of shared plan 23 and rebuilt
its 571239 and 571253 byte layouts. Both matched their recorded hashes.
The smaller ELF charges 1080 loader + 13233 packed reader + 37781 fixed
+ 496323 main + 4573 side + 18249 net picture. No cache ships.
The trace-assisted reconstruction checked all 3141622 bytes directly
(see sharing/replay-result.json). This is not a fresh standalone run.

Shell user plus system seconds including compilation, I/O, subprocesses,
hashes and process startup, measured on a shared host

| Task | User | System | Wall |
|---|---:|---:|---:|
| Original branch search |110.787|15.982|131.795|
| Buffered branch search |56.198|9.533|69.469|
| Shared plan rebuild and exact reconstruction |122.852|20.037|168.619|
| Final local proofs, tests and audits |31.231|19.681|94.914|

Forecast CPU alone was 101.906 and 42.340 seconds respectively, already
included. Reconstruction took 63.496 CPU seconds within the rebuild.
Preliminary proof/test runs cost another 15.414 CPU seconds including a
missing import failure. Single-run comparisons under variable contention
are not stable speed estimates. Historical searches and cache construction,
remote CI, repository operations and interactive inspection are outside
these incremental costs. No claim about other x86 programs.
