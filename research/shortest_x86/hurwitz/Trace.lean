import Replay
open Hurwitz

def initial : Ranks :=
  ⟨fun _ _ => 0, fun _ => 0, fun _ => 0, 0, 0, 0, 0, 0,
   fun _ _ => ⟨fun _ => 0, 0, 0⟩⟩

def showFit (f : Fit) : List Nat :=
  [f.best.val, f.age.val] ++ (List.finRange 4).map f.score

def main : IO Unit := do
  let mut s := initial
  for i in [:290] do
    let x : Symbol := ⟨(if i ≥ 8 then 0 else (i%13)*73%256), by split <;> omega⟩
    let c := s.last.val/16
    let pre := s.pre
    let hist := s.history
    s := learn 15 s x
    -- Materialize changed rows and scores to avoid recursive recomputation.
    let values := (List.finRange 8).map (s.vocab pre)
    s := {s with vocab := put s.vocab pre (fun j => values[j.val]!)}
    for k in [:3] do
      let f := s.fits k c
      let fees := (List.finRange 4).map f.score
      let cached := {f with score := fun p => fees[p.val]!}
      s := {s with fits := put s.fits k (put (s.fits k) c cached)}
    let row := [s.count,s.last.val,s.pre,s.history,s.run,s.positions hist] ++
      (List.finRange 8).map (fun j => (s.vocab pre j).val) ++
      (List.range 3).flatMap (fun k => showFit (s.fits k c))
    IO.println (String.intercalate " " (row.map toString))
  for p in List.finRange 4 do
    for n in [1:8] do
      IO.println s!"{branch p (2*n)} {branch p (2*n+1)}"
  for r in List.finRange 8 do
    for b in [false,true] do
      IO.println (zigzag (train r b))
