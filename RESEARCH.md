# Research and credits

MinArc grew out of experiments with general compression and enwik9. General uses the Flex Joint 2 search. Aspen, MS5 and MR03 are project names for earlier experiments. The references below credit ideas and related work. They do not establish equivalence or transfer a theorem to MinArc.

## Selecting a model

- Jorma Rissanen, [Modeling by shortest data description](https://doi.org/10.1016/0005-1098%2878%2990005-5) (1978). Minimum Description Length motivates the objective. In `core/fit.cpp`, the cost of describing a leaf competes with the estimated cost of coding its bits. The encoder later compares actual serialized candidates. The estimate guides the search and can miss a better tree.
- Nikhil Krishnan and Dror Baron, [A Universal Parallel Two-Pass MDL Context Tree Compression Algorithm](https://barondror.com/pdf/KrishnanBaron032015.pdf). PTP-MDL is a close precedent for fitting a context tree and transmitting quantized probabilities before coding the data. See the probability grids in `core/prob.h`. General also explores time splits, alternative representations and adaptive corrections.
- Frans Willems, Yuri Shtarkov and Tjalling Tjalkens, [The Context-Tree Weighting Method: Basic Properties](https://www.cs.cmu.edu/~aarti/Class/10704_Fall16/CTW.pdf) (1995). CTW recursively mixes distributions across tree structures. It provides a useful comparison for MinArc’s explicit tree selection.

## Predicting and coding bits

- Matthew V. Mahoney, [Adaptive Weighing of Context Models for Lossless Data Compression](https://cs.fit.edu/media/TechnicalReports/cs-2005-16.pdf) (2005), and Byron Knoll’s [cmix](https://www.byronknoll.com/cmix.html). PAQ and cmix inform the experiments combining predictions from several histories. See `core/adapt.h` and `core/boost.h` for MinArc’s corrections and match hints.
- Ian H. Witten, Radford M. Neal and John G. Cleary, [Arithmetic coding for data compression](https://doi.org/10.1145/214762.214771) (1987). The binary arithmetic coder in `core/codec.h` narrows an integer interval using each predicted probability. Finite precision and stream termination contribute to the final size.

## Software and data

The build uses GCC, libstdc++, OpenMP and [zlib](https://zlib.net/). The CLI uses Python’s standard library. Historical measurements include Matt Mahoney’s [Large Text Compression Benchmark](https://mattmahoney.net/dc/textdata.html) enwik9 data derived from Wikipedia. No corpus, external predictor weights or prebuilt executables are distributed here.

## Online context mixing

OCM1 was developed in the MinArc research build after studying the online mixing in Kamila Szewczyk’s [Calgary 511,909-byte entry](https://mattmahoney.net/dc/calgary-511909.zpaq). It uses its own integer predictor, model state and arithmetic stream. The archive needs no pretrained weights or Calgary-specific information.

## Structured self-extractors

Clinton Mills’s December 2026 [Calgary Challenge entry](https://mattmahoney.net/dc/calgary.html)
motivated this experiment. MinArc uses its own region planner, recursive
least-squares predictor, packed-row arithmetic coder and byte-pair grammar
for restoration instructions. The [measurements](proofs/STRUCTURED.md)
charge each of these components to the executable that uses it.

## Causal prediction in the standalone reader

Alexander Rhatushnyak's [2010 Calgary submission](https://mattmahoney.net/dc/cc580.zip)
inspired the two confidence thresholds, layered prediction, dynamic Markov
state splitting, recurring-distance inference and separate formatting channel.
MinArc implements these in its own switching model. The entry's compressed
source, word list and state table are not distributed or required. See the
[experiment and accounting](proofs/CAUSAL.md).
