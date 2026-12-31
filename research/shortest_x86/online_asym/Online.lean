import Init

namespace OnlineAsym

structure Plan where
  bank : Nat
  shift : Nat
  rate : Nat
  separate : Bool
  relative : Bool

structure State where
  weights : Nat → Int := fun _ => 0
  history : Nat := 0
  last : Nat := 0

def side (p : Nat) := decide (16384 ≤ p)
def low (p : Nat) := if side p then 32767-p else p

def lane (bank : Nat) (s : State) (p : Nat) :=
  if bank = 0 then 0 else if bank = 1 then
    (if low p < s.last then 1 else 0)
  else s.history % 8

def key (separate high : Bool) (context : Nat) :=
  if separate then 2*context + (if high then 1 else 0) else context

def cell (cfg : Plan) (s : State) (p : Nat) :=
  key cfg.separate (side p) (lane cfg.bank s p) * (16384 / 2^cfg.shift) +
    low p / 2^cfg.shift

def clip (v : Int) := max (-134217728) (min 134217728 v)
def clamp (v : Int) := (max 0 (min 32767 v)).toNat

def correction (cfg : Plan) (w : Int) (x : Nat) :=
  if cfg.relative then (w * (x+1 : Nat) + 2^(cfg.rate-1)) / 2^cfg.rate
  else (w + 2^(cfg.rate-15)) / 2^(cfg.rate-14)

def adjusted (cfg : Plan) (s : State) (p : Nat) :=
  clamp (low p + correction cfg (s.weights (cell cfg s p)) (low p))

def forecast (cfg : Plan) (s : State) (p : Nat) :=
  let q := adjusted cfg s p
  if side p then 32767-q else q

def update (w : Int) (miss : Bool) (q : Nat) :=
  clip (w + (if miss then 65536 else 0) - (2*(q : Int)+1))

def advance (cfg : Plan) (s : State) (p : Nat) (y : Bool) : State :=
  let k := cell cfg s p
  let miss := y != side p
  let v := update (s.weights k) miss (adjusted cfg s p)
  let hist := if cfg.bank = 2 then s.history+1 else
    if cfg.bank ≥ 3 then 2*s.history + (if (if cfg.bank = 3 then y else miss) then 1 else 0)
    else s.history
  ⟨fun i => if i = k then v else s.weights i, hist%8, low p⟩

theorem legal (cfg : Plan) (s : State) (p : Nat) : forecast cfg s p < 32768 := by
  unfold forecast adjusted clamp
  dsimp only
  split <;> omega

theorem bounded (w : Int) (miss : Bool) (q : Nat) :
    -134217728 ≤ update w miss q ∧ update w miss q ≤ 134217728 := by
  unfold update clip
  omega

theorem direction (w : Int) (q : Nat) (hw : -134217728 ≤ w ∧ w ≤ 134217728)
    (hq : q < 32768) : update w false q ≤ w ∧ w ≤ update w true q := by
  simp [update,clip]
  <;> omega

theorem separateKeys (a b : Nat) : key true false a ≠ key true true b := by
  simp [key]
  <;> omega

theorem separateCells (a b buckets i j : Nat) (hi : i < buckets) (hj : j < buckets) :
    key true false a*buckets+i ≠ key true true b*buckets+j := by
  have h := separateKeys a b
  rcases Nat.lt_or_gt_of_ne h with l|l
  · have m := Nat.mul_le_mul_right buckets (Nat.succ_le_of_lt l)
    rw [Nat.succ_mul] at m
    omega
  · have m := Nat.mul_le_mul_right buckets (Nat.succ_le_of_lt l)
    rw [Nat.succ_mul] at m
    omega

theorem untouched (cfg : Plan) (s : State) (p i : Nat) (y : Bool)
    (h : i ≠ cell cfg s p) : (advance cfg s p y).weights i = s.weights i := by
  simp [advance,h]

-- The forecast has no label argument. Inductively, with the same base
-- forecasts and recovered labels, both machines expose the same next state.
def replay (cfg : Plan) (s : State) : List (Nat × Bool) → State
  | [] => s
  | (p,y)::xs => replay cfg (advance cfg s p y) xs

theorem replay_append (cfg : Plan) (s : State) (xs ys : List (Nat × Bool)) :
    replay cfg s (xs++ys) = replay cfg (replay cfg s xs) ys := by
  induction xs generalizing s with
  | nil => rfl
  | cons a xs ih =>
    cases a
    simp [replay,ih]

-- One-cell examples exercise the two directions on opposite tails.
example : update 0 true 0 = 65535 ∧ update 0 false 0 = -1 := by decide
example : update 134217728 true 3 = 134217728 := by decide

-- A surprise on the low side changes both tails only if folded.
def toy (separate : Bool) : Plan := ⟨0,14,22,separate,false⟩
def afterMiss (separate : Bool) := advance (toy separate) {} 4095 true

example : forecast (toy true) (afterMiss true) 4095 > 4095 ∧
    forecast (toy true) (afterMiss true) 28672 = 28672 ∧
    forecast (toy false) (afterMiss false) 28672 < 28672 := by decide

end OnlineAsym

open OnlineAsym

def main : IO Unit := do
  for rate in [22,31] do
    for bank in [:5] do
      for sep in [false,true] do
        for rel in [false,true] do
          let cfg : Plan := ⟨bank,12,rate,sep,rel⟩
          let mut s : State := {}
          for i in [:128] do
            let p := #[0,32767,16383,16384,4095,28672,5000,27767,8000][i%9]!
            let y := decide (i%7 < 3)
            IO.println s!"{cell cfg s p} {forecast cfg s p}"
            s := advance cfg s p y
            IO.println (s.weights (cell cfg s p))
