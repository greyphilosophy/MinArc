# Calgary research transfer

This branch is for exchanging a single reproducible test input. Keep it separate from main.
The fixture contains the PR 99 teacher's arithmetic and formatting streams for the first
12 files of Calgary. It derives from MinArc's transcode of Alexander Rhatushnyak's
[2010 entry](https://mattmahoney.net/dc/cc580.zip). The GEO and PIC streams, executables,
and learned forecasts are excluded. This is public benchmark data. Never use this folder
for confidential inputs or credentials.

The Calgary research transfer workflow verifies the output before uploading a single
MinArc-SIGNALS ZIP for seven days. Download the artifact on each worker using the run ID
and an authenticated GitHub CLI with Actions read access. Choose a new directory.

    gh run download "$RUN_ID" -R greyphilosophy/MinArc -n MinArc-SIGNALS -D "$OUT"
    echo "c704aaea42d9c0d1a942f47640ebb527c97667b6a61132ec86b13e8baee6eb0b  $OUT/SIGNALS" | sha256sum -c -

Use the extracted 576,719,872-byte file with the [Spark workers](../shortest_x86/four_heads/SPARK.md).
Use a different output directory for the worker. An x86-64 Linux host with Python 3.11+,
GCC 14 and binutils can also regenerate SIGNALS from the repository root with
`python3 -m research.transfer.build`. The generator compiles and runs native code.

Use the workers from PR #204 commit `f388bd04789361ac5b517928250bf42f1506811a`.
The transfer branch adds only the input generator, its fixture and the packaging workflow.
Find the latest run with

    gh run list -R greyphilosophy/MinArc --branch research/transfer-signals --json databaseId,name,status,conclusion
