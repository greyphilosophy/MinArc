# Sharing neural state between vocabulary tiers

This manual CPU experiment isolates repeated word ranks on the full Calgary
text trace. It leaves General and CUDA code unchanged. It cannot establish
a full archive gain. First occurrences, spellings, other lanes, reconstruction
of the original corpus and their costs are outside the rank codec.

## Results

The static Linux x86-64 reader recovered all 713,882 input bytes for every
row in prices.csv in fresh working directories with empty environments.
The best packet has 433,191 bytes. The independent control has 433,197.
In the winner the hot stream stays at 169,571 bytes, warm grows by 12 to
115,165 and cold shrinks by 18 to 85,590. Fully shared costs 434,090.
A six-byte gain cannot pay for more than five extra bytes of specialized
decoder code if strict improvement is required.

Each packet includes 20 bytes for count, magic with policy ID and three
lengths, plus 62,845 bytes of padded tags (0, 10, 11). Each of the three
range streams includes four final bytes. Zero-initialized weights and
retrieval entries train during decoding and require no transmitted tables.
The common stripped static reader adds 1,803,496 bytes, giving 2,236,687
bytes for the winner including the reader. This exceeds the raw trace.
The encoder is a separate 23,096-byte dynamically linked tool, unnecessary
for recovery. No archive wrapper, checksum or executable launcher is charged.
The reader is for trusted experimental packets.

The winning policy uses 1,728,512 bytes for model arrays versus 2,580,480
independent. Process peak RSS in KiB from Linux wait4 includes process
startup and buffers and can reflect the launcher. Timing columns give one
local run in seconds per policy including I/O. The 25 encodes and decodes
sum to 15.56 wall and 15.47 CPU seconds, excluding compilation, trace
generation and the harness. Timing and RSS are diagnostics only.

## Search and certificate

Ranks 0–127, 128–1151 and 1152–22263 use 7, 10 and 15 offset bits.
The fixed sparse neural predictor uses 512 weights per bit position,
signed clipping at 7 in int8 storage, scale 64, online updates and 851,968
direct-mapped scalar recall entries per bank. All tiers use local previous
offsets. Tag order determines the chronological update order across streams.

ID = 5 * weight partition + retrieval partition. Codes 0 through 4 are
independent, hot+warm, hot+cold, warm+cold and all shared. ID 3 wins.
SharedTiers.lean covers the five partitions up to bank renaming, formalizes
update visibility and replay by chunks, and checks the unique minimum
over all 25 measured tuples with any common reader charge. The price rows
are empirical premises. The Lean proofs do not verify the C++ implementation
or optimize other hyperparameters. The certificate applies to this frozen
predictor only. No hardware training or additional dependencies in MinArc.

## Reproduction

Use Linux x86-64, g++ 14.2 with static libraries, Python 3 and Lean 4.19.
NumPy is needed only to extract the trace. Keep all generated inputs and
packets private. Run from this directory.

    g++ -O3 -std=c++17 -Wall -Wextra -Werror -s tier.cpp -o enc
    g++ -Os -std=c++17 -Wall -Wextra -Werror -static -s -DREADER tier.cpp -o dec
    python audit.py
    lean -DwarningAsError=true SharedTiers.lean
    python ranks.py /private/cache/signals /private/ranks.bin
    python bench.py /private/ranks.bin > /private/replay.csv

Compare ID, hot, warm, cold, packet and sha256 against prices.csv.
Reader size can vary across builds. The benchmark checks the trace hash,
framing, and byte identity for all candidates. The offline audit checks
the numerical proof inputs, empty and boundary cases for all policies,
truncation, trailing data and invalid policy IDs. Pin the independent
control and winner using the hashes in prices.csv.
