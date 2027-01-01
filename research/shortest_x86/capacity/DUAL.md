# Paired online readers

From the repository root on Linux x86-64 with GCC 14.2, binutils 2.44 and Python 3.11+:

    python research/shortest_x86/standalone.py --dual /path/to/book1 /tmp/book1.run
    python -m research.shortest_x86.capacity.dual /path/to/book1 --jobs 5
    python -m unittest research.shortest_x86.capacity.test_dual
    lean research/shortest_x86/capacity/Dual.lean

This opt-in raw-byte experiment competes with the fast standalone menu.
It does not use the multi-file Calgary transforms, learned dictionary or
frozen model traces. The earlier 179 KB result measured only a transformed
stream. This benchmark cannot establish a gain for that reader.

Every model uses the same order 0–4 count prior, bit tree and total recurrent
width. Expert weights start at zero. Distinct deterministic input perturbations
break symmetry. The two 128-wide experts have separate embeddings, state and
output weights, sharing only the prior and decoded history. The 256-wide
control trains on the identical bit sequence. No model or side file is loaded.

* Parallel averages probabilities and trains both independently.
* Residual adds the second score to the first logit and trains the second
  expert on the combined prediction error.
* Specialized routes by whether the previous byte is ASCII lowercase.
  Both states advance and only the routed expert learns.
* Competitive blends using a per-bit-tree-node gate updated after each
  observation by the signed error times the difference in forecasts.

The JSON ledger measures 768,771 original bytes. The stream includes the
four-byte range flush. Reader bytes include all remaining ELF bytes, length,
initialization, architecture, parameters, routing, code and padding. The
selected ELF itself specifies the choice. RAM is the zero-initialized load
segment in bytes, including output, excluding stack and file mappings.
Timings are wall seconds under five-way concurrency and exclude compilation.
The winner saves 254 stream bytes and adds 240 reader bytes. With plain -Oz
it instead loses 18 bytes. The ordering depends on the toolchain.

Each architecture searches -Oz alone and with either -fno-tree-ter or
-fno-inline. The smallest complete ELF for each is executed with empty
working directory, empty environment and closed input (devnull). All five
outputs and the fast baseline matched exactly. Only locally built images
are executed. The other ten variants contribute sizes only.

Dual.lean models idealized fixed-grid combinations, training signals and
the gate direction. The certificate compares the 15 reported sizes. It
does not prove the floating-point implementation, actual measurements,
or a minimum beyond that menu. The specialized routing rule and all rates
are experimental choices.
