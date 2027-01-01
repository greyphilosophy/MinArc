import Std

namespace PackedState

-- Inlining preserves the abstract forecast/update order, including rounding
-- inside f and learn. The machine code is validated by replay.
variable {S X P : Type}
def call (f : S → X → P) (learn : S → P → Bool → S)
    (s : S) (x : X) (y : Bool) : P × S :=
  let p := f s x
  (p, learn s p y)

theorem inlineForecast (f : S → X → P) (learn : S → P → Bool → S)
    (s : S) (x : X) (y : Bool) :
    call f learn s x y = (f s x, learn s (f s x) y) := rfl

-- SCAS with DF clear reads a valid span and changes flags. The next
-- comparison replaces those flags. Only the cursor is live across it.
def scan (cursor width limit : Nat) : Option Nat :=
  if cursor + width ≤ limit then some (cursor + width) else none

theorem maskStride (i n : Nat) (ok : i + 8 ≤ n) :
    scan i 8 n = some (i + 8) := by simp [scan, ok]

def filter (i n : Nat) (patched : Bool) : Option Nat :=
  if patched then (scan i 4 n).bind (fun j => scan j 1 n) else scan i 1 n

theorem filterStride (i n : Nat) (ok : i + 5 ≤ n) (patched : Bool) :
    filter i n patched = some (i + (if patched then 5 else 1)) := by
  have h4 : i + 4 ≤ n := by omega
  have h1 : i + 1 ≤ n := by omega
  cases patched
  · simp [filter, scan, h1]
  · have finalStep : scan (i+4) 1 n = some (i+5) := by
      unfold scan
      exact if_pos ok
    have firstStep : scan i 4 n = some (i+4) := if_pos h4
    change (scan i 4 n).bind (fun j => scan j 1 n) = some (i+5)
    rw [firstStep]
    exact finalStep

-- Absolute byte positions of the four relative branches after shortening.
theorem relocation :
    0x330 + 104 = (0x39b : Nat) - 3 ∧
    0x33d + 21 = (0x354 : Nat) - 2 ∧
    0x342 + 16 = (0x354 : Nat) - 2 ∧
    0x35d - 3 + 216 = (0x332 : Nat) + 256 := by decide

def price (packed loader : Nat) :=
  loader + packed + 37781 + 496323 + 4573 + 18253 - 4

-- Pairs are (source mask, packed reader bytes) in ledger order.
def measured : List (Nat × Nat) := [(0, 13233), (1, 13249), (2, 13234), (4, 13240), (8, 13241), (16, 13262), (5, 13249), (9, 13246), (13, 13254), (17, 13249), (20, 13262), (21, 13262), (24, 13266), (29, 13267), (31, 13266), (32, 13236), (96, 13238), (128, 13236), (36, 13244), (100, 13239), (132, 13243), (48, 13263), (112, 13249), (144, 13263), (256, 13236), (512, 13238), (768, 13238), (1024, 13237), (1280, 13234), (1536, 13237), (1792, 13235), (2048, 13236), (4096, 13233), (8192, 13233), (12288, 13233), (20480, 13230), (24576, 13244), (28672, 13233), (36864, 13244), (40960, 13233), (45056, 13244), (53248, 13237), (57344, 13235), (61440, 13237), (20736, 13232), (20992, 13235), (21248, 13235), (21504, 13233), (21760, 13230), (22016, 13234), (22272, 13233), (22528, 13233), (20482, 13234), (20484, 13234), (20608, 13233)]

def emitted := measured.flatMap fun r =>
  [price r.2 1080, price r.2 1079] ++
  (if r.1 = 0 ∨ r.1 = 20480 then [price r.2 1076] else [])

theorem certificate :
    measured.length = 55 ∧ emitted.length = 112 ∧
    (20480,13230) ∈ measured ∧ price 13230 1076 = 571232 ∧
    571232 ∈ emitted ∧ emitted.all (fun n => decide (571232 ≤ n)) = true ∧
    measured.all (fun r => decide (13230 ≤ r.2)) = true := by decide +kernel

theorem lowerBound (r : Nat × Nat) (h : r ∈ measured) (loader : Nat)
    (floorCost : 1076 ≤ loader) : 571232 ≤ price r.2 loader := by
  have hmin : 13230 ≤ r.2 :=
    of_decide_eq_true (List.all_eq_true.mp certificate.2.2.2.2.2.2 r h)
  unfold price
  omega

def retain (old new : Nat) := if new < old then new else old

theorem nonRegression (old new : Nat) : retain old new ≤ old := by
  unfold retain
  split <;> omega

theorem stableTie (old : Nat) : retain old old = old := by
  simp [retain]

end PackedState
