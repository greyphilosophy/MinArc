# Comparing different arithmetic representations

Five distinct arithmetic streams reproduce the same 18,022,496 binary decisions and file identities before text expansion and line-break restoration. The width path sends every decision. The four object-aware paths recover 8,064 bits from previously decoded obj2 structures. The checker compares each recovered decision with the pinned trace and encodes the result again to recover the exact original main stream. Probabilities are local to each reader and are discarded only after this check.

The optimizer keys each path by the exact file sequence, bit sequence, side bytes, seismic payload and picture payload. Python compares the bytes themselves. Digests in the evidence are for auditing. This produces two classes because the line-break streams differ. A replacement always carries its own reader, metadata and payload. Equal intermediate observations do not authorize swapping arbitrary reader states. The final comparison requires full Calgary reconstruction evidence for every path, including those with different continuations.

| Input | Main including objects | Packed reader | Side | Loader | Picture stored | Full ELF | Cheapest ELF |
|---|---:|---:|---:|---:|---:|---:|---:|
| Width | 497026 | 12928 | 4628 | 1102 | 18275 | 571740 | 571733 |
| Object control | 496757 | 13127 | 4628 | 1102 | 18275 | 571670 | 571663 |
| Joint curvature | 496533 | 13201 | 4628 | 1102 | 18275 | 571520 | **571513** |
| Switching | 496660 | 13154 | 4573 | 1098 | 18271 | 571537 | 571534 |
| Teacher | 496418 | 13209 | 4573 | 1098 | 18271 | 571350 | **571347** |

Every total includes 37,781 seismic bytes. The reader includes its tables, model constants, seismic headers and alignment. All five retain the identity and eight comparison masks including zero. The first three also allow implicit storage of the four trailing zero bytes. The last two already use it. This gives 64 images. Three narrowed comparisons reduce the winning loader to 1,095 bytes. The winning arithmetic data is unchanged from the teacher input. The gain over the previous 571,534-byte class experiment is 187 bytes, and the gain over the best incoming executable is three bytes.

### Verification boundary

The search verifies every loader handoff against its pinned inner ELF. The full cached replays check all 14 Calgary files against the hash-verified 3,141,622-byte reference. The search reuses those replay receipts, while the new native check runs the selected ELF directly. No cache, external index or selection flag ships. Intermediate.lean proves observational equivalence, checked omission, common-continuation substitution, the need for explicit equal outputs across different continuations, and preservation of the minimum when reducing by class. Its numerical certificate covers the supplied 64 prices. The byte counts, grouping and decoder runs are measured inputs. There is no claim about unseen inputs or arbitrary programs.

### Reproduce

From research/shortest_x86 on Linux x86-64, use Python 3.11+, g++ with C++17 and Lean 4.19.0. INPUT contains width, control, joint, switching and teacher files with .run and .trace suffixes. Each trace consists of a little-endian 16-bit forecast, an 8-bit file index and an 8-bit outcome per event. The exact hashes are in classes/intermediate_inputs.json. These private checkpoints and corpus data are external to git.

```sh
python3 frontier_cli.py intermediate --audit
python3 frontier_cli.py intermediate INPUT CALGARY NEW_DIRECTORY
chmod +x NEW_DIRECTORY/winner.run
python3 classes/verify_native.py NEW_DIRECTORY/winner.run CALGARY NEW_DIRECTORY/native.json
```

The audit command checks the cost table and recorded evidence without running executables. The second command requires all five checkpoints and traces. It runs the loader handoffs and checks the arithmetic streams. The last command checks native reconstruction without the traces. Run proofs/check-v1.sh from the repository root for the proofs and receipt tests.
