# Generating line-break intervals from the decoder

With the inputs from README.md, run from the repository root

```sh
python -m research.shortest_x86.precision.bands "$BASE" "$CAL" "$CACHE" "$out"
lean -DwarningAsError=true research/shortest_x86/precision/Bands.lean
```

The decoder already counts characters since the last decoded newline.
For book2, reuse that column and the existing letter class. Assign columns
0–3 to group 0, 4–9 to group 1, then use six-column groups until the final
group starting at 94. A newline resets the column. Other files retain
their previous rules. No interval endpoints are stored. These are generated
prediction contexts, not a reconstruction of every maximal run in the
interval-count theorem.

The screen repriced 1,547 settings in three successive groups on all
248,986 side decisions. It selected the first shortest packet per group.
The existing book1 and other-file rules survived. The selected book2 rule
ignores the next word length, adds two to the column, clips at 100 and
divides by six. Three equivalent expressions cost 571,587, 571,590 and
571,585 bytes as complete executables. Dividing first by three and then
by two for book2 lets the other files reuse the first division.

Compared with the 571,610-byte control, the side packet fell from 4,573
to 4,555 bytes and the compressed decoder from 13,128 to 13,121. All
remaining components total 553,909 bytes. This minimum covers four linked
descriptions, not every setting screened. No comparison against newer
independent branches is implied.

Each outer ELF was run to its inner handoff. A separate build of the
winner replayed all 14 files with pinned forecasts and matched all 3,141,622
bytes. No standalone end-to-end timing is claimed. The measured run used
261.927 CPU seconds including screening, builds, handoffs and cached replay,
301.239 elapsed seconds and 312,696 KiB peak process RSS. This excludes
prior checkpoint and trace creation, exploratory screening, proof checking
and packaging. See evidence/bands.json for individual prices and hashes.
