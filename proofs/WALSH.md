# Portable masked-history competition

The opt-in General command tries the same integer arithmetic stream that can
be used as a short-block terminal. The self-extractor has its own much larger
predictor. Its [Calgary search](../research/shortest_x86/dequant/stream/README.md)
and the portable offer have different price models.

## Complete archive costs on one thread

| Input | Raw | Default | Offered | Selected | Default encode CPU s | With option CPU s | Selected decode CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|
| dependent | 8,192 | 7,354 | 7,290 | 7,290 | 3.712 | 6.258 | 0.685 |
| noise | 8,192 | 8,281 | 8,310 | 8,281 | 6.789 | 6.156 | 0.502 |
| constant | 512 | 90 | 59 | 59 | 1.006 | 0.646 | 0.563 |
| text | 8,192 | 3,033 | 5,805 | 3,033 | 11.948 | 8.592 | 1.633 |
| binary | 8,192 | 1,362 | 2,687 | 1,362 | 7.570 | 9.688 | 1.732 |
| mixed | 7,536 | 347 | 5,531 | 347 | 6.657 | 6.964 | 1.000 |

The selected archive was decoded through the CLI in every case. Losses and
ties keep the prior archive byte for byte. The [full measurements](../evidence/walsh-general.json)
include SHA-256, elapsed time, maximum single-process RSS and both decode costs.
The comparison used Python 3.12.16 and GCC 14.2.0 on a shared Linux x86-64
host with one thread. The baseline had automatic selection enabled. The
timings represent individual runs and can vary with host load. The portable module adds
4,926 source bytes to an installation which already has Python
and MinArc. That figure includes the encoder and search. The distribution
cost is separate from the wire size.

The first three inputs are designed controls. The dependent stream copies the
parity of four bits from the previous byte to the new high bit and fills the
remaining bits from a seeded generator. The noise is random.Random(42) and
the constant run contains 512 copies of A. The last three serve as checks
outside the predictor design. The text is the first 8,192 bytes of the
README at `fea88cb`, the binary the first 8,192 bytes of the locally compiled
core/online, and the mix has sixteen byte ramps followed by eighty copies
of `predictive models and exact reconstruction` followed by a newline.
All fit the default 8 MiB chunk.

On all 3,141,622 Calgary bytes the standalone portable candidate used
**2,010,333 bytes** with framing and passed a fresh byte comparison.
The encode took 55.966 CPU seconds and the decode
73.261. See [the receipt](../evidence/walsh-calgary.json).
This is the cost of one forced candidate. The
[622,424-byte General archive](IMAGE_MODELS.md) recorded in a separate
experiment is smaller, so this candidate would lose against that archive.
This comparison uses the recorded default price and a fresh measurement of
the new option. It does not claim a new General Calgary record.

## Wire format and bounds

An MNW1 file contains the four-byte magic, raw size (little-endian u64),
packet size (little-endian u32), 32-byte SHA-256 of the source and one packet.
The packet stores a one-byte four-bit mask followed by the renormalization
bytes and a four-byte big-endian lower endpoint. Older archives are unchanged.
Older readers need an upgrade to decode MNW1. The terminal alone uses the
caller's framing and length.

On up to 4,096 pilot bytes, subtract the mean per bit in exact integer
arithmetic and transform the residual columns over the 256 possible previous
bytes. Reprice the default four-bit mask, the strongest squared Walsh
coefficient and a deterministic weighted sample when available. Store the
best pilot mask on the wire and start counts from scratch. A supplied valid
mask can skip this discovery pass. The decoder never needs the pilot,
candidate list or a history database.

Each bit uses a causal smoothed count from the selected previous-byte bits
and the bit position, rescaling both counts near 4,096. The 15-bit bin p
gives odd weight 2p+1. The inclusive split is lo + floor((hi−lo) × weight /
65,536). Matching high bytes are emitted until the endpoints differ in the
leading byte. The lower endpoint terminates the stream. Decoding checks
length, mask, termination, trailing data and the raw digest.

[WalshOffer.lean](WalshOffer.lean) proves the complete-price selection
bound and tie behavior. The arithmetic interval and product bounds appear
in [Arithmetic.lean](../research/shortest_x86/dequant/stream/Arithmetic.lean).
Execution and recovery are tested separately.
