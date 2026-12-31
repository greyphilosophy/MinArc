# Stroke models in a self-extracting Calgary reader

This optional x86-64 experiment ports [PR 146](https://github.com/greyphilosophy/MinArc/pull/146)
to the packed raster decoder. It uses the existing count table and local/global
mixer. This is a feature port, not an emulation of the General reader.
It does not change the defaults or embed an answer for any pixel.

* **contours** adds 48 contexts from paired transition distances, horizontal
  and vertical runs, two-row tile populations and six diagonal rays.
* **trajectory** adds 24 contexts from triples of transition distances and
  pairs of nonadjacent rows. **extended** combines these two groups.
* **wide** learns a 128-unit head online from 24 horizontal and vertical
  views. It generates its initial weights in the decoder. **joint** uses
  both groups and the head. The embedding table occupies 1,572,864 bytes
  of working memory. Its initializer and update code contribute to ELF size.
* **compact** tracks one transition per row in six existing windows.
  **cross** also conditions on other local neighborhoods. **slim** keeps
  both directions in 16-bit windows and replaces persistent runs with a
  bounded estimate from the left window.
* **slow-** increases the mixer update shift from 13 to 14. Controls use the
  existing 28 features. Every reader uses the existing fixed Calgary layout,
  including 513,216 raster bytes at a 216-byte stride. The feature code uses
  the supplied stride and previously decoded bits. Tests include unrelated
  2- and 32-byte strides. All these measurements are in-sample.

## Reproduce

On Linux x86-64 use the [followers](../followers/README.md) and
[vocabulary](../vocabulary/README.md) build instructions with the PR 99 seed,
pinned teacher signals and all 14 manifest files. This run used GCC 14.2,
-O3 for the host codec and the existing -Oz link. Use fresh output directories.

```sh
cli=research/shortest_x86/frontier_cli.py
python3 "$cli" followers build FIRST SEED CALGARY SIGNALS
python3 "$cli" vocabulary build SECOND SEED CALGARY SIGNALS
python3 "$cli" contours bench RASTERS FIRST/winner.run CALGARY
python3 -m research.shortest_x86.contours.combine JOINT RASTERS SECOND/winner.run CALGARY
python3 "$cli" contours audit
python3 -m unittest research.shortest_x86.contours.test_port
```

Both input executables are hash pinned. Bench verifies the corpus, reuses
the unchanged streams, recodes the entire raster for each plan and checks
the host decode byte for byte. Combine takes the same arithmetic streams
from the ELF tails, restores the four zeros and checks the stream hashes.
Each build checks the unpacked inner image and the control must reproduce
its pinned ELF. Each command replays its selected executable with empty
environment, null stdin and only the executable in a temporary directory.
Full replay targets the controls and best enabled port. Keep the corpus, signals and executables
private. Audit reads checked-in evidence without running any binaries.

## Accounting and proof

Each ELF costs 1,080 loader bytes + packed prefix + 37,467 remaining geo
bytes + main + 4,573 side bytes + picture stream minus four loader-supplied
trailing zeros. The packed prefix includes the reader, tables and first
4,800 geo bytes. Main is 493,831 for large and 493,761 for cross4096.
The choice is compiled into the priced reader. No external weights, reader,
dictionary or selector are required for extraction.

Port.lean proves properties of the abstract feature encodings, clipping,
causality and break-even thresholds. Prices.lean proves minimum membership
and a lower bound across the 56 measured triples. The audit recomputes all
prices, checks roster, order, stream sharing and replay hashes, and requires
the generated Lean input to match. Lean trusts the measurements. It does
not prove the compiler, decoder or optimality outside these 14 plans × two
word models × two layouts. Run the two Lean commands from the contours
directory with a fresh temporary directory in RUNNER_TEMP.

```sh
lean -DwarningAsError=true -o "$RUNNER_TEMP/Port.olean" Port.lean
LEAN_PATH="$RUNNER_TEMP" lean -DwarningAsError=true Prices.lean
```

## Measured executable bytes

The table uses the better of the two layouts independently for each word
model. Packed refers to the whole compressed prefix for cross4096.
The delta is relative to its 569,579-byte control.

| Raster | Picture | Large ELF | Packed | Cross4096 ELF | Delta |
|---|---:|---:|---:|---:|---:|
| base | 18253 | 569632 | 14449 | 569579 | +0 |
| trajectory | 18076 | 569808 | 14806 | 569759 | +180 |
| contours | 18452 | 570385 | 15003 | 570332 | +753 |
| extended | 18627 | 570663 | 15103 | 570607 | +1028 |
| wide | 18082 | 569925 | 14913 | 569872 | +293 |
| joint | 18594 | 570947 | 15404 | 570875 | +1296 |
| compact | 18221 | 569684 | 14531 | 569629 | +50 |
| cross | 18289 | 569746 | 14544 | 569710 | +131 |
| slow-base | 18372 | 569772 | 14464 | 569713 | +134 |
| slow-trajectory | 17955 | 569693 | 14793 | 569625 | +46 |
| slow-extended | 18022 | 570046 | 15098 | 569997 | +418 |
| slow-joint | 17947 | 570299 | 15411 | 570235 | +656 |
| slim | 18145 | 569687 | 14621 | 569643 | +64 |
| slow-slim | 18111 | 569670 | 14610 | 569598 | +19 |

The minimum with a port enabled is 569,598 bytes. Slow-slim saves 142
picture bytes but costs 161 packed bytes. Slow-joint saves the most
picture bytes (306) and costs 962 packed bytes. None earns promotion.

## Native evidence and limits

The original large and cross4096 controls were rebuilt byte for byte.
The successful native receipts here are **prior runs** of those exact
executables (the local forum-port control and vocabulary/native.json).
Both exited zero with empty stderr and reconstructed all 3,141,622 bytes
in manifest order, SHA-256
`3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`.
Peak child RSS was 778,072 and 777,884 KiB respectively. The new attempts
on both controls and four attempts on slow-slim all ended with signal 9
before stdout. See interruptions.json. The signal alone does not establish
a cause. **The 569,598-byte candidate lacks a complete native replay.**
Its raster round trip and loader check do not substitute for that test.
The minimum is a size result. Only the overall winner has prior standalone
evidence among the two minima.

The reproduction commands fail closed on a replay error. Results are
saved before replay. To retry the port independently from the repository
root, with JOINT the local combine output and CALGARY the originals:

```sh
python3 - <<'PY'
from research.shortest_x86.contours.run import HERE, Path, json, native
rows=json.loads((HERE/'combined.json').read_text())['rows']
v=next(x for x in rows if x['name']=='slow-slim' and not x['columns'])
native.verify_pinned(Path('JOINT/slow-slim/rows.run'),Path('CALGARY'),
                     Path('retry.json'),v['total'],v['sha'])
PY
```

## Run costs

| Operation | CPU seconds | Wall seconds |
|---|---:|---:|
| Large raster builds, host codecs and layout checks, four batches | 3,802.986 | 667.542 / 268.665 / 889.169 / 661.201 |
| Rebuild cross4096 from seed and signals | 600.700 | 1,408.236 |
| Repack and check 28 cross4096 layouts | 138.277 | 241.426 |
| Six interrupted native runs | 3,147.877 | See interruptions.json |
| Two aborted setup/control runs | 134.161 | 0.571 / 133.965 |
| Metered research subtotal | 7,824.000 | Overlapping |

These are user plus system CPU seconds including child processes.
Nested per-plan timing in results.json and combined.json is included
once. Per-worker peak values are cumulative child high-water marks.
The first six plans ran together, then compact/cross, the four initial
slow variants and the two slim variants ran in separate batches. The
reproduction command schedules all 14 directly. The aborted runs include
fixing a geo configuration mismatch caught by the control. One diagnostic
relink was unmetered. The subtotal excludes development, tests, Lean,
CI, existing checkpoints and teacher generation. Prior successful native
runs cost 1,385.135 and 1,440.218 CPU seconds respectively, excluded here.
No completed port decode time can be inferred from interrupted trials.
