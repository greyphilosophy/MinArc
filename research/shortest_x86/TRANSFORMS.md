# Calgary round 11

The smallest complete Linux x86-64 file in this search is **573,566 bytes**.
The winning program uses the round 10 model. Changing the static mask array
to eight-byte alignment reduced the loader by 48 bytes. No new transform
beat that control. The [receipt](round11.json) records all 190 prices.

The 497,190-byte main arithmetic stream, 5,702 bytes of side information
and 37,783 seismic sample bytes are fixed. The other physical sections
are shown below. The packed column includes the decoder and all 4,800
seismic header bytes. The loader includes ELF headers, alignment, tables,
embedded parameters, inverse code and any primary index. No external
dictionary, model, or transform selector is available at replay.

| Representative | Packed | Loader | Picture | Whole ELF | Change vs round 10 |
|---|---:|---:|---:|---:|---:|
| Round 10 control | 12,968 | 1,696 | 18,275 | 573,614 | 0 |
| Aligned control | 12,968 | 1,648 | 18,275 | **573,566** | −48 |
| Best linear table, masks 1, 2, 4 | 13,011 | 1,760 | 18,275 | 573,721 | +107 |
| Inline linear, three low bits | 13,014 | 1,664 | 18,275 | 573,628 | +14 |
| Inline cubic | 13,002 | 1,664 | 18,275 | 573,616 | +2 |
| Paired seismic header bytes | 13,084 | 1,728 | 18,275 | 573,762 | +148 |
| Paired picture bytes, depth 16 | 13,000 | 1,696 | 41,274 | 596,645 | +23,031 |
| Paired picture rows, depth 16 | 13,023 | 1,696 | 31,267 | 586,661 | +13,047 |
| Paired picture bytes, depth 2,048 | 13,001 | 1,696 | 40,904 | 596,276 | +22,662 |
| Paired picture rows, depth 2,048 | 13,039 | 1,696 | 30,318 | 585,728 | +12,114 |
| Previous-byte rank | 13,004 | 1,728 | 18,275 | 573,682 | +68 |
| Cyclic BWT | 12,940 | 1,824 | 18,275 | 573,714 | +100 |
| Lyndon cycles | 12,939 | 1,856 | 18,275 | 573,745 | +131 |

## What was searched

* Nine control widths from 32 down to 24 reproduce the original layout.
  Twelve additional rows use eight-byte mask alignment at widths 32 and 31.
  Each width tests the unchanged bank selector, four inline Boolean expressions
  and a three-bit linear replacement.
* In the prefix mixer, take five low bits of the previous two bytes XORed
  together. These are causal previous-byte prediction errors. Replace the
  high three index bits of the fourth weight bank with three parity checks.
  Group independent triples of five-bit masks by their seven nonzero span
  elements. Each of 155 spaces has 168 ordered bases. Minimize the sum of
  parity XOR counts before sharing, then choose lexicographically. Each of
  the 155 representatives uses a 32-byte table. Equal partitions admit
  relabeling of weight rows. This does not establish equal executable prices
  for arbitrary basis implementations.
* Three additional tables apply AND, OR and cubic shears to the low label bit.
  The inline expressions above use the full byte history.
* Two reversible modular Haar lifting steps pair seismic header bytes at
  strides 1 and 4. Four picture trials pair adjacent packed bytes or scanlines
  at strides 1 and 216. The depth 16 trials include both the transform and
  the search-depth change. Depth 2,048 retains the incumbent setting.
  Seismic numeric samples retain their existing model.
* Three causal prediction ranks swap the predicted byte with zero at lags
  1, 4 and 192. The other ranks are unchanged.
* Two sorts operate on the seismic headers. Cyclic BWT embeds the primary
  row in machine code. The second sort factors the input into Lyndon words,
  orders rotations by periodic extension and inverts last-to-first cycles.

These are single changes and the explicitly enumerated combinations above.
The experiment reuses the existing arithmetic payload. It does not enumerate
all compositions, retrain the main model or search every x86 program.

## Evidence and reproduction

[Families.lean](Families.lean) proves the linear kernel and elementary basis
identities, Boolean shear inverse, modular pair inverse, causal rank inverse
and last-to-first reconstruction given valid predecessor traces. The latter
theorems assume correct row and cycle witnesses. The sort implementations,
ELF generation, measured lengths, and execution are checked empirically.
The Python verifier checks the menu and reconstructs the earlier Lean proofs.
The generated round 11 theorem uses Frontier.expand to prove coverage,
attainment and the lower bound over the previous certified set plus these
190 measured rows. Its trusted inputs include the measured byte counts.
It makes no global shortest-program claim.

Every price includes a separate CHECK build that reproduces its complete
inner ELF byte-for-byte. All 186 fixed-picture variants recover the same
inner file. The four new picture
streams each pass the original region check against the lifted input, then
a separate compiled decoder reads the stored tail of each final ELF, runs
the inverse and compares all 513,216 bytes against the manifest picture.
The winner and both depth 2,048 picture programs were also run in full. Each must reproduce the
14 sorted files concatenated with no extra bytes. No claim of independent
full-program verification is made for every losing wrapper.

Run from research/shortest_x86 with the round 10 dependencies, cc580.zip,
the verified Calgary directory, and the round 10 executable.

```sh
python families.py bench cc580.zip calgary round10.run --jobs 5 --deep-replays --output round11.run --receipt local.json
python families.py check --receipt local.json
python families.py check
python verify_frontier.py 11 round11.run calgary
python -m unittest test_families test_frontier test_recursive
```

The optimizer accepts only the pinned archive, corpus and incumbent.
The executable prints the sorted concatenation to standard output.
Its SHA-256 is `36dffe02fa43ab98e49a7efd9a8f2da161babaa3fbee8f34bb1804c7747052c2`.
The 3,141,622 output bytes have SHA-256
`3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`.

## Recorded costs

The completed round 11 search used 2,132.238 CPU seconds including setup,
repeated header trials and reader checks. The final proof used 257.583,
picture-only validation 826.281 and three successful whole-file replays
11,209.441 seconds. Of those, 3,683.929 were for the winner. The completed
benchmark total is 14,425.543 CPU seconds on the shared Xeon Platinum 8573C
environment. These timings reflect heavy contention. The benchmark excludes
development and retries, including a 1,200-second wall timeout, killed runs
and two incomplete short-chain picture replays whose complete CPU totals
were unavailable. The successful winner ran in 4,172.586 wall seconds with
a recorded high-water mark of 757,560 KiB. All 14 file hashes, lengths
and offsets are in the receipt.
