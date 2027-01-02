# Predicting width from document structure

Run from the repo root with NumPy and g++ on the raw 14-file Calgary set.

    python -m research.shortest_x86.capacity.profiles /tmp/cal --jobs 7
    python -m unittest research.shortest_x86.capacity.test_profiles

The ledger contains whole-file profiles and 24 consecutive book1 sections.
Features are empirical estimates. Byte entropy and quarter-to-quarter
entropy gap use raw bytes. Lag mutual information, conditional entropies,
effective context count, excess conditional information and held-out
conditional-mean residual autocorrelation use low nibbles. Rank proxy is
squared nuclear norm over squared Frobenius norm of a two-symbol past/future
frequency table on the low two bits. These projections lose information.
Neither effective context count nor rank proxy bounds the required network.

We compare 12 four-expert widths at rate 2/64. Sections 1–8 fit a fixed
width and two standardized three-nearest-neighbor selectors. One uses
the current section profile (encoder only), the other the preceding profile
and seven training transitions. Labels use actual emitted stream bytes.
The evaluation is exploratory because earlier full-file width experiments
already informed the candidate set. Only book1 has architecture labels.

With resets, all three choose 256 and tie the per-section minimum on all
16 evaluation sections (197204 bytes). With continuous learning they
still all choose 256 (157302 versus 157011 hindsight bytes). The causal
trailing-three comparison was added after examining this reversal. It
ranks all 12 ongoing models by their preceding three section costs and
scores 157036. Holding 64 fixed would score 157052 in hindsight. The
256-wide stream beats 64 in sections 1–11 and loses in 12–24.

Continuous counts are emitted bytes per section of separate full streams,
with the final flush charged to the last section. Each sum matches the
earlier full width ledger. Selecting chunks from those streams is a
counterfactual diagnostic. It does not implement a switching decoder.
The numbers exclude model maintenance, boundary effects of re-encoding,
routing, ELF and other reader costs. No new archive win is claimed.
