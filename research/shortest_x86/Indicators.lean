import Std

namespace Indicators
abbrev Q := Std.Internal.Rat
abbrev Mask := Fin 32

-- Exact-rational specification of the residual calibrator. C++ rounds
-- intermediate values to float and the final prediction to 12 bits.
structure State where
  window : List Q := []
  fast : Q := 0
  slow : Q := 0
  signal : Q := 0
  up : Q := 0
  down : Q := 0
  mean : Q := 0
  variance : Q := 1/1000
  wealth : Q := 1/2

def push (x : Q) (xs : List Q) := x :: xs.take 31

theorem boundedWindow (x : Q) (xs : List Q) : (push x xs).length ≤ 32 := by
  simp [push]
  omega

def bollinger (xs : List Q) (p : Q) : Q :=
  let avg := xs.foldl (· + ·) 0 / 32
  let v := xs.foldl (fun a x => a+x*x) 0 / 32 - avg*avg
  let d := xs.headD 0 - avg
  if xs.length = 32 ∧ d*d > 4*v then (1/2-p)/8 else 0

theorem warmup (xs : List Q) (p : Q) (h : xs.length < 32) :
    bollinger xs p = 0 := by simp [bollinger, Nat.ne_of_lt h]

def macd (s : State) := s.fast-s.slow-s.signal
def rsi (s : State) := ((s.up-s.down)/(1/100+s.up+s.down))/64
def kalman (s : State) (e : Q) :=
  let prior := s.variance + 1/1000000
  let gain := prior/(prior + 1/8)
  (s.mean + gain*(e-s.mean), (1-gain)*prior)

def likelihood (p : Q) (y : Bool) := if y then p else 1-p
def kelly (w p a : Q) (y : Bool) :=
  let win := w*likelihood a y
  let old := (1-w)*likelihood p y
  (win/(win+old))*(1023/1024)+1/2048

-- With integer wealth and likelihood units, fixed sharing allocates
-- exactly the post-observation mass and retains positive stakes.
def stake (x y : Nat) := 2046*x+(x+y)
theorem conserved (x y : Nat) :
    stake x y + stake y x = 2048*(x+y) := by unfold stake; omega
theorem survives (x y : Nat) (h : 0 < x+y) :
    0 < stake x y ∧ stake x y < 2048*(x+y) := by unfold stake; omega

def alt (m : Mask) (s : State) (p : Q) :=
  let z := if m.val % 16 = 0 then (1/2-p)/8 else
     (if m.val.testBit 0 then bollinger s.window p else 0) +
     (if m.val.testBit 1 then macd s / 4 else 0) +
     (if m.val.testBit 2 then rsi s else 0) +
     (if m.val.testBit 3 then s.mean else 0)
  let q := p + p*(1-p)*z
  if q < 1/8192 then 1/8192 else if q > 8191/8192 then 8191/8192 else q

def predict (m : Mask) (s : State) (p : Q) :=
  if m.val = 0 then p else if m.val.testBit 4 then p+s.wealth*(alt m s p-p) else alt m s p

def learn (m : Mask) (s : State) (p : Q) (y : Bool) : State :=
  let e := (if y then 1 else 0)-p
  let f := s.fast+(e-s.fast)*(2/13)
  let l := s.slow+(e-s.slow)*(2/27)
  let k := kalman s e
  -- Inactive channels may evolve here but are never read by predict.
  { window := push e s.window, fast := f, slow := l
    signal := s.signal+(f-l-s.signal)/5
    up := s.up+((if e>0 then e else 0)-s.up)/14
    down := s.down+((if e<0 then -e else 0)-s.down)/14
    mean := k.1, variance := k.2, wealth := kelly s.wealth p (alt m s p) y }

theorem control (s : State) (p : Q) : predict 0 s p = p := rfl
theorem neutral : macd {} = 0 ∧ rsi {} = 0 ∧ (kalman {} 0).1 = 0 := by decide
theorem symmetric : kelly (1/2) (1/2) (1/2) true = 1/2 := by decide

-- File boundaries reset history. Each observation supplies the causal
-- forecast, a decoder decision function and the expected encoder label.
structure Event where
  reset : Bool
  p : Q
  readBit : Q → Bool
  label : Bool

def prior (s : State) (z : Event) : State := if z.reset then {} else s

def valid (m : Mask) (s : State) : List Event → Prop
  | [] => True
  | z::zs => z.readBit (predict m (prior s z) z.p) = z.label ∧
      valid m (learn m (prior s z) z.p z.label) zs

def decode (m : Mask) (s : State) : List Event → List Bool
  | [] => []
  | z::zs =>
    let b := z.readBit (predict m (prior s z) z.p)
    b :: decode m (learn m (prior s z) z.p b) zs

theorem exact (m : Mask) (s : State) (xs : List Event) (h : valid m s xs) :
    decode m s xs = xs.map Event.label := by
  induction xs generalizing s with
  | nil => rfl
  | cons z zs ih =>
    obtain ⟨eq,rest⟩ := h
    rw [decode,eq,ih _ rest]
    rfl

def least (p : Nat) (xs : List Nat) := xs.contains p && xs.all fun x => decide (p ≤ x)
theorem minimum (p : Nat) (xs : List Nat) (h : least p xs = true) :
    p ∈ xs ∧ ∀ x ∈ xs, p ≤ x := by simpa [least,List.all_eq_true] using h
end Indicators
