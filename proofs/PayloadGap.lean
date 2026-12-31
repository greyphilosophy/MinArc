import Std

namespace MinArc.PayloadGap

-- Signed values allow regions on which MinArc wins. File prices measure
-- only arithmetic renormalizations. Framing is billed once for the stream.
structure Region where
  name : String
  raw : Nat
  original : Nat
  reordered : Nat
  champion : Nat

def excess (r : Region) : Int := (r.original : Int) - r.champion
def orderEffect (r : Region) : Int := (r.original : Int) - r.reordered
def remainderGap (r : Region) : Int := (r.reordered : Int) - r.champion

def total (f : Region → Int) (rows : List Region) := (rows.map f).sum

theorem separate (rows : List Region) :
    total excess rows = total orderEffect rows + total remainderGap rows := by
  induction rows with
  | nil => rfl
  | cons x xs ih =>
    simp only [total, List.map_cons, List.sum_cons] at ih ⊢
    unfold excess orderEffect remainderGap at *
    omega

-- A decoder can start a block with a 32-bit lookahead and return 30 bits
-- at its end. This leaves exactly two termination bits per interval.
theorem closes (blocks : Nat) : 32*blocks - 30*blocks = 2*blocks := by omega

structure Frame where
  header : Nat
  tags : Nat
  blocks : Nat
  guard : Nat
  padding : Nat

def charge (f : Frame) : Int :=
  (f.header : Int) + f.tags + 2*f.blocks + f.guard + f.padding

def billed (f : Frame) (cost : Region → Nat) (rows : List Region) : Int :=
  charge f + total (fun r => (cost r : Int)) rows

theorem ledger (rows : List Region) (m c : Frame) :
    billed m Region.original rows - billed c Region.champion rows =
      total excess rows + (charge m - charge c) := by
  induction rows with
  | nil => simp [billed,total]
  | cons x xs ih =>
    simp only [billed,total,List.map_cons,List.sum_cons] at ih ⊢
    unfold excess at *
    omega

-- Decoder/package deltas are distinct from payload deltas.
theorem package (m c reader source script saving : Int) :
    (m + reader) - (c + source + script - saving) =
      (m - c) + (reader - (source + script - saving)) := by omega

-- A pair of totals alone cannot identify which model caused the difference.
theorem ambiguous (delta : Int) (x y : Int) (different : x ≠ y) :
    x + (delta-x) = y + (delta-y) ∧ delta-x ≠ delta-y := by omega

end MinArc.PayloadGap
