# Three-tier words in standalone Calgary programs
For the newer direct arithmetic predictor comparison, see [DIRECT.md](DIRECT.md).

The opt-in x86-64 frontier compares two complete rank-based offers with
the pinned 569,173-byte neural incumbent. The [rank experiment](RANK.md)
describes the 25-way sharing screen. Its static test reader is not embedded
in either full offer. Each program includes a freestanding reader.

| Component (bytes) | Independent | Warm/cold recall |
|---|---:|---:|
| Rank packet, including tags, lengths and mode | 433197 | 433191 |
| Literal and dictionary events, including objects | 651107 | 651107 |
| GEO after the first 4800 bytes | 37781 | 37781 |
| Line breaks | 4573 | 4573 |
| PIC | 18253 | 18253 |
| Packed reader and first 4800 GEO bytes | 5571 | 5569 |
| Loader, metadata and padding, net of omitted tail | 1076 | 1076 |
| Complete ELF | 1151558 | 1151550 |

All 14 files are recovered in manifest order. Sharing improves the rank
packet by six bytes and the packed prefix by two. The incumbent wins by
582,377 bytes. At fixed other charges the shared offer would require a
residual of 68,729 bytes or fewer to win. This compares two explicit
rank replacements. It does not test feeding rank features into the
incumbent predictor.

## Method

The pinned signal tape supplies the transformed lanes during encoding only.
On the concatenated text lanes, runs of letters or high bytes up to length
24 with a following delimiter participate in a move-to-front dictionary.
Raw FF is escaped as FF 00. FF length spelling inserts a new word and FF FF
takes a rank from the neural packet. All other bytes, including the two
object lanes, are literals. A binary order-one adaptive range coder prices
this residual. Each decoded repeat moves the selected word to the front.
The reader reverses the original text transformations and uses the seed's
line-break and raster streams. Regenerating GEO with the seed schedule
must reproduce its original bytes exactly.

Both modes initialize all weights and caches from zero. They differ only in
which recall bank handles cold references. The common reader reserves
three arrays in BSS even when only two are used. The executable includes
the policy ID. Neither mode transmits trained weights or needs the trace,
the seed, installed libraries or an external dictionary to run.

[Receipts](calgary.json) separate common setup, incremental builds and
standalone replay. Times are seconds. Add parent CPU and child user and
system CPU for build costs. Peak RSS is in KiB. The metered round excludes
historical seed, signal capture, incumbent discovery and exploratory builds.
The two offers were replayed concurrently for this measurement. The CLI
reruns them serially. Native replay copies each executable into its own empty
directory with empty environment and closed input, checks exit and stderr,
and compares every output byte. Only aggregate measurements are published.

[FullTiers.lean](FullTiers.lean) checks the lookup and rank-offset laws,
the minimum of exactly these three measured totals and the residual bound.
[SharedTiers.lean](SharedTiers.lean) covers bank sharing on the rank stream.
The byte measurements and native executions are empirical evidence. Neither
proof establishes correctness of a compiler or an unrestricted minimum.

## Reproduce from the repository root

Use Linux x86-64, Python 3.11+, NumPy, GCC/G++ 14.2, GNU binutils and Lean
4.19. The search directory must be new and support executable files.
Keep the inputs and all generated programs private.

    cli=research/shortest_x86/frontier_cli.py
    python3 "$cli" tier-sharing audit
    python3 -m unittest research.shortest_x86.tier_sharing.test_full
    lean -DwarningAsError=true research/shortest_x86/tier_sharing/FullTiers.lean
    python3 "$cli" tier-sharing bench NEW_DIRECTORY SEED CALGARY SIGNALS INCUMBENT

The seed is the 571239-byte champions.bank.ANCHOR. SIGNALS uses the
suffix.screen.PIN digest. INCUMBENT must match full.CONTROL. The command
writes report.json and best.run after exact standalone checks. Toolchain
changes may alter packaging. Reprice before applying this certificate
to a different build. The full benchmark is manual.
