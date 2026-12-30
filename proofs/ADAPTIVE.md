# V2 adaptive predictor

[Mixer.lean](Mixer.lean) adds one root opcode to [V1](LANGUAGE.md). The original decoder and theorems retain their original meanings. V2 interprets a leading byte 20 followed by one byte of output length and a little-endian ANS rank. All other programs go through V1. The opcode was previously invalid at the root. A byte 20 inside a literal remains ordinary data.

## What is shared with native OCM1

For each bit the model builds 23 hashed context features and a match hint. It mixes them with four context-selected weight vectors. After the observed bit, both sides update the same count cells and integer weights. The sparse Lean tables reproduce native indexing, tag collisions and repeated row updates. Each program starts from fresh state.

The native archive uses arithmetic coding and checksums. The Lean research language quantizes the predictor's probability to V1's binary ANS frequencies. It packs the resulting bits back into bytes. These are distinct representations. An OCM1 archive is not a V2 program.

The trace fixture covers text, repetition, binary values and long runs. The Lean and C++ implementations produced identical probabilities at all 7,904 bit positions. This is a regression test on one input. There is no theorem equating the C++ executable with Lean on every input.

## Guarantees and limits

- `synchronized` proves the rank reader follows the encoder's updates for every bit list and starting model. `online_roundtrip` proves byte recovery for the full range of the count field, 0 through 255 bytes.
- `improve` compares one eligible adaptive program with a valid V1 seed and retains that seed on ties or longer inputs. `improve_spec` proves output preservation and a non-increasing byte count. Use this function for scoped experiments. The low-level constructor `online` requires a length below 256.
- `preserves` and `non_regression` prove that every valid V1 program keeps its meaning and the V2 minimum is at most the V1 minimum for every finite input. `solveV2` is an exhaustive reference algorithm. Its search is impractical for large inputs.
- `zero_optimal` proves that every nonempty run of up to 255 zero bytes has a two-byte optimum in V2. A zero rank is represented with no payload bytes. For example, `[20,3]` produces three zeros. No program shorter than two bytes succeeds on nonempty output. V1 needs three bytes for runs of length 2 through 255.

Program cost includes opcode, count and rank bytes. Framing, the shared interpreter and proof files are outside that objective.

## Reproduce

Run `bash proofs/check-v1.sh` with Lean 4.19.0 from the repository root. The script checks both language versions and a fixed trace digest. When the native OCM1 changes are present, `python3 test_trace.py` also performs a byte-for-byte comparison of freshly generated probability traces.
