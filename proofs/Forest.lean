import Init

namespace Forest

-- Quantized LSTM-style cell, with truncation toward zero for signed divisions.
def clip (limit x : Int) := max (-limit) (min limit x)
def gate (x : Int) := max 0 (min 64 x)
structure Cell where
  memory : Int
  hidden : Int

def advance (old : Cell) (x err keep : Int) : Cell :=
  let f := gate (keep - (err.natAbs : Int).tdiv 4 + old.hidden.tdiv 16)
  let i := gate (48 - keep.tdiv 2 + (err.natAbs : Int).tdiv 4)
  let o := gate (40 + x.tdiv 4 + old.hidden.tdiv 8)
  let c := clip 64 (x + err.tdiv 2 + old.hidden.tdiv 4)
  let m := clip 256 ((f*old.memory + i*c).tdiv 64)
  ⟨m, (o * clip 64 m).tdiv 64⟩

theorem boundedMemory (old : Cell) (x err keep : Int) :
    -256 ≤ (advance old x err keep).memory ∧ (advance old x err keep).memory ≤ 256 := by
  simp only [advance, clip]
  omega

-- Three graph schedules. A split requires capacity and surplus observations.
def allowSplit (threshold visits total nodes : Nat) : Prop :=
  threshold ≤ visits ∧ visits + 2 * threshold ≤ total ∧ nodes < 262144

theorem nestedThresholds (v t n : Nat) (h : allowSplit 16 v t n) :
    allowSplit 8 v t n ∧ allowSplit 4 v t n := by
  unfold allowSplit at *
  omega

theorem splitBound (s v t n : Nat) (h : allowSplit s v t n) : n+1 ≤ 262144 :=
  h.2.2

-- Each successful continuation increments both cursors by one.
def accepted (source cursor mismatches : Nat) :=
  8 ≤ source ∧ source < cursor ∧ mismatches ≤ 2

theorem causalMatch (source cursor err k : Nat) (h : accepted source cursor err) :
    source + k < cursor + k ∧ 6 ≤ 8 - err := by
  unfold accepted at h
  omega

-- Quantized probability bucket, match availability, context class, depth.
def routes (k kind depth bucket : Nat) (active matchFound : Bool) :=
  [k, 8+kind*16+depth+(if active then 8 else 0),
    72+bucket+(if matchFound then 16 else 0)]

theorem validRows (k kind depth bucket : Nat) (a b : Bool)
    (hk : k < 8) (hc : kind < 4) (hd : depth < 8) (hp : bucket < 16) :
    ∀ r ∈ routes k kind depth bucket a b, r < 128 := by
  intro r h
  simp only [routes, List.mem_cons, List.not_mem_nil, or_false] at h
  cases a <;> cases b <;> simp at h <;> omega

-- A split carries one tag plus two little-endian lengths.
inductive Tree where
  | leaf (data : List UInt8) (payload : Nat)
  | split (left right : Tree)

def raw : Tree → List UInt8
  | .leaf d _ => d
  | .split l r => raw l ++ raw r

def cost : Tree → Nat
  | .leaf _ n => 1+n
  | .split l r => 9 + cost l + cost r

theorem reconstructSplit (l r : Tree) (xs : List UInt8) (k : Nat)
    (hl : raw l = xs.take k) (hr : raw r = xs.drop k) :
    raw (.split l r) = xs := by simp [raw, hl, hr]

def choose (a b : Nat) := if b < a then b else a

theorem splitPrice (l r : Tree) (prior : Nat) :
    choose prior (cost (.split l r)) < prior ↔ 9 + cost l + cost r < prior := by
  unfold choose
  simp only [cost]
  split <;> omega

theorem memberBound (old native tree : Nat) :
    88 + choose (choose old native) tree ≤ 88 + old := by
  unfold choose
  split <;> split <;> omega

end Forest
