# Transferring learned state at contraction

From the repository root with GCC 14.2 and binutils 2.44 on Linux x86-64:

    python -m research.shortest_x86.capacity.transfer /path/to/book1 --jobs 6
    python -m unittest research.shortest_x86.capacity.test_transfer
    lean research/shortest_x86/capacity/Transfer.lean

Each independently built reader starts from zero. The 4×256 reader uses
2/64 and the differentiated 32×27 reader uses 7/64 and mask 12. For
book1 the switch occurs after 393216 bytes. The retained widths are 64
and 6. No full-width probes occur after contraction. This makes direct
truncation a different control from the older periodic probe benchmark.

* Fixed keeps the original width.
* Truncate drops the tail at the cut.
* Project takes the normalized sum within each strided group of coordinates.
* Merge aligns signs with the first output-weight column in a group,
  averages signed activations and embeddings, and sums signed outputs.
* Distill trains an extra narrow output head on each expert's full
  probabilities using the prefix of its hidden features, then swaps
  heads at the cut. This is a shared-feature student.
* Progressive discards coordinates in four stages beginning halfway
  to the cut. Surviving coordinates learn between reductions.
* Basis estimates one direction per group with six power iterations on
  the learned output-weight Gram matrix, starting from the all-ones vector.
  This is a blockwise approximation, not full PCA.

The three group transforms use coordinate index modulo retained width.
They transform hidden state, embedding rows and output columns together.
The input perturbations after contraction still follow the original prefix
seed rule. Future nonlinear recurrent dynamics need not preserve the score.
Lean checks the two-coordinate score identity, exact merging for equal
activations, residual decomposition and index bound. It does not certify
floating-point behavior or global optimality.

All prices include the full static ELF, header, code, initialization and
terminated arithmetic stream. The ledger lists three build sizes per plan.
The smallest build per plan runs with empty environment, empty directory
and no input. The writable segment includes the original full arrays and
output buffer. This tests active width, not peak memory reduction.
