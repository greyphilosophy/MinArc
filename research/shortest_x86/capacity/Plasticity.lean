import Std

namespace MinArc.Plasticity

-- One independent state per expert. Size units are 1/512 bit.
structure State where
  fast : Nat := 1024
  slow : Nat := 1024
  persistence : Nat := 0
  cool : Nat := 0
  left : Nat := 0
  deriving DecidableEq, Repr

def grid : List (List Nat) := [0,0,0,0] ::
  [4,16,64].flatMap fun b => [0,256,384].map fun t => [b,t,1024,4096]

theorem coverage : grid.length = 10 ∧ grid.Nodup := by decide

-- The input is the binary32 representation of the probability assigned
-- to the observed bit, clamped below at 2^-16. One exponent step is 512.
def charge (raw : Nat) := 127*512 - (max raw (111*2^23))/16384

theorem boundedCharge (raw : Nat) : charge raw ≤ 8192 := by
  unfold charge
  omega

def fast (s : State) (x : Nat) := (31*s.fast+x)/32
def slow (s : State) (x : Nat) := (511*s.slow+x)/512
def high (s : State) (x : Nat) :=
  decide (20*fast s x > 20*slow s x + 37*512)
def persist (s : State) (x : Nat) :=
  (63*s.persistence + (if high s x then 512 else 0))/64

def alarm (s : State) (x t pos : Nat) (early : Bool) :=
  !early && decide (4096 ≤ pos) && s.cool == 0 && high s x && decide (t ≤ persist s x)

def step (t pos : Nat) (early : Bool) (s : State) (x : Nat) : State :=
  if alarm s x t pos early then ⟨fast s x,fast s x,0,4096,1024⟩
  else ⟨fast s x,slow s x,persist s x,s.cool-1,s.left-1⟩

def rate (early : Bool) (boost : Nat) (s : State) :=
  if early then 64 else if s.left > 0 then boost else 1

def safe (s : State) := s.fast ≤ 65536 ∧ s.slow ≤ 65536 ∧
  s.persistence ≤ 512 ∧ s.left ≤ s.cool ∧ s.cool ≤ 4096 ∧ s.left ≤ 1024

theorem init : safe {} := by unfold safe; decide

theorem bounded (s : State) (x t pos : Nat) (early : Bool)
    (hs : safe s) (hx : x ≤ 8*8192) : safe (step t pos early s x) := by
  have hp : persist s x ≤ 512 := by
    unfold safe at hs
    unfold persist
    split <;> omega
  unfold safe at *
  unfold step
  split <;> simp only [fast,slow] <;> omega

theorem stricter (s : State) (x t u pos : Nat) (early : Bool) (le : t ≤ u)
    (h : alarm s x u pos early = true) : alarm s x t pos early = true := by
  simp [alarm] at *
  exact ⟨h.1, Nat.le_trans le h.2⟩

theorem reset (s : State) (x t pos : Nat) (early : Bool)
    (h : alarm s x t pos early = true) :
    step t pos early s x = ⟨fast s x,fast s x,0,4096,1024⟩ := by simp [step,h]

theorem refractory (s : State) (x t pos : Nat) (early : Bool) (h : 0 < s.cool) :
    alarm s x t pos early = false ∧ (step t pos early s x).left = s.left-1 ∧
    (step t pos early s x).cool = s.cool-1 := by
  have hn : alarm s x t pos early = false := by simp [alarm,Nat.ne_of_gt h]
  simp [step,hn]

-- Only an expert's own observed losses and the common phase clock matter.
def run (t : Nat) (s : State) (events : List (Nat × Bool × Nat)) :=
  events.foldl (fun m e => step t e.1 e.2.1 m e.2.2) s

theorem causal (t : Nat) (s : State) (xs ys : List (Nat × Bool × Nat)) :
    run t s (xs ++ ys) = run t (run t s xs) ys := by simp [run,List.foldl_append]

theorem isolated {ι : Type} (i : ι) (s : State) (t : Nat)
    (xs ys : List (ι → Nat × Bool × Nat))
    (eq : xs.map (fun x => x i) = ys.map (fun y => y i)) :
    run t s (xs.map fun x => x i) = run t s (ys.map fun y => y i) := by rw [eq]

-- Both fast and slow are updated on this sample. Even when their gap
-- exceeds 1.85 bits, a first spike cannot meet a persistence gate of 256.
theorem singleSpike (s : State) (x t pos : Nat) (early : Bool)
    (zero : s.persistence = 0) (threshold : 8 < t) :
    alarm s x t pos early = false := by
  have hp : persist s x < t := by
    unfold persist
    rw [zero]
    split <;> omega
  simp [alarm, Nat.not_le.mpr hp]

theorem decay (s : State) (x : Nat) (quiet : high s x = false)
    (active : 0 < s.persistence) : persist s x < s.persistence := by
  simp [persist,quiet]
  omega

-- The boost is applied on the next byte. Timing is independent of its size.
theorem following (s : State) (x t pos b : Nat)
    (h : alarm s x t pos false = true) :
    rate false b (step t pos false s x) = b := by
  rw [reset _ _ _ _ _ h]
  simp [rate]

end MinArc.Plasticity

namespace MinArc.Plasticity

-- Because the EMA rounds down, 449 is an invariant upper bound when
-- initialized at zero. Setting the threshold above that would disable it.
theorem ceiling (s : State) (x t pos : Nat) (early : Bool)
    (h : s.persistence ≤ 449) : (step t pos early s x).persistence ≤ 449 := by
  unfold step
  split
  · exact Nat.zero_le _
  · simp only [persist]
    split <;> omega

def sustained : Nat → Nat
  | 0 => 0
  | n+1 => (63*sustained n + 512)/64

set_option maxRecDepth 4096 in
theorem delays :
    sustained 47 < 256 ∧ sustained 48 ≥ 256 ∧
    sustained 100 < 384 ∧ sustained 101 ≥ 384 := by decide

end MinArc.Plasticity
