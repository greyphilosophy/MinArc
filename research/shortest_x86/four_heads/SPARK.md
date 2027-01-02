# Split a full Calgary run across two Sparks and a Linux x86-64 host

Use one checkout of the same commit on every machine. Run outside the repository's tracked paths, in an executable private directory on local disk. Use Python 3.11+, GNU g++ and a little-endian CPU. The forecast worker uses a portable square root and disables floating-point contraction. It trains and predicts sequentially on CPU. No CUDA or PyTorch is needed. The x86-64 packaging host still uses the original SSE square root.

## Inputs and privacy

Supply the existing, private 576,719,872-byte teacher file as SIGNALS. Its SHA-256 must be
`c704aaea42d9c0d1a942f47640ebb527c97667b6a61132ec86b13e8baee6eb0b`.
It contains the target bits. Keep it, all forecasts and all executables private. Share only the printed JSON metrics, compiler versions and errors. A Spark needs neither the Calgary directory nor the seed. If the file is absent, stop and report that input missing. Use separate, new output directories.

## Spark agents

From the repository root, set SIGNALS to the absolute input path and OUT to a new path on each host. Preserve existing workloads. Run one worker per host. On the first Spark use

    umask 077
    g++ --version
    ionice -c 3 nice -n 19 python3 -m research.shortest_x86.four_heads.worker emit "$OUT" "$SIGNALS" --model shared22000

On the second Spark use

    umask 077
    g++ --version
    ionice -c 3 nice -n 19 python3 -m research.shortest_x86.four_heads.worker emit "$OUT" "$SIGNALS" --model incumbent --model shared4096

Without --model a single worker runs all three serially. Each accepted file must have exactly 72,089,984 bytes and the same hash as the full x86-64 reference. A mismatch fails closed. Do not alter compiler flags to bypass a failed comparison. ARM64 compatibility requires a successful run on the actual host.

## Final packaging and recovery

Collect only the three validated .forecast files into one private CACHE directory on the x86-64 host. The host regenerates all C++ from the checkout and checks the copied forecasts before packaging. Use a new WORK directory and the same SEED and CALGARY inputs as the local benchmark.

    python3 -m research.shortest_x86.four_heads.worker resume "$WORK" "$SEED" "$CALGARY" "$CACHE"

This step builds all twelve layouts and runs the cheapest executable for each model. It does not move standalone decoding to ARM. A forecast hash match alone is insufficient for standalone verification. The complete result includes the minimum ELF and a JSON report in WORK. Record worker times separately from local packaging and decoding. Use a quiet host and allow memory headroom for other services. The standard serial run avoids overlapping the large readers.
