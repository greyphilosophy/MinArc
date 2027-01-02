import Hidden

namespace MinArc.Spectral.TimeFrequency

abbrev Signal := Nat → Int

-- A half-open interval [start,start+width). Absolute phase lets neighboring
-- frames share samples without rotating their coefficients.
def block (x : Signal) (start : Nat) : Nat → Int
  | 0 => 0
  | n+1 => block x start n + x (start+n)

theorem split (x : Signal) (s n m : Nat) :
    block x s (n+m) = block x s n + block x (s+n) m := by
  induction m with
  | zero => simp [block]
  | succ m ih => rw [← Nat.add_assoc, block, ih, block, Nat.add_assoc s, Int.add_assoc]

theorem slide (x : Signal) (s width hop : Nat) :
    block x (s+hop) width =
    block x s width - block x s hop + block x (s+width) hop := by
  have h := split x s hop width
  rw [Nat.add_comm hop, split] at h
  omega

def sample (x : Signal) (bin shift : Nat) : Signal :=
  fun t => x t * cosine (Hidden.phase t bin + shift)

def coefficient (x : Signal) (bin shift start width : Nat) :=
  block (sample x bin shift) start width

def power (x : Signal) (bin start width : Nat) :=
  let a := coefficient x bin 0 start width
  let b := coefficient x bin 4 start width
  a*a+b*b

def spectrogram (x : Signal) (width hop frame bin : Nat) :=
  power x bin (frame*hop) width

-- Applies to each quadrature separately. With overlap only hop terms
-- leave and hop terms enter. Squared powers themselves are not additive.
theorem advance (x : Signal) (bin shift width hop frame : Nat) :
    coefficient x bin shift ((frame+1)*hop) width =
      coefficient x bin shift (frame*hop) width -
      coefficient x bin shift (frame*hop) hop +
      coefficient x bin shift (frame*hop+width) hop := by
  rw [Nat.succ_mul]
  exact slide _ _ _ _

theorem coherentPower (x : Signal) (k s n m : Nat) :
    power x k s (n+m) = power x k s n + power x k (s+n) m +
      2*(coefficient x k 0 s n * coefficient x k 0 (s+n) m +
         coefficient x k 4 s n * coefficient x k 4 (s+n) m) := by
  unfold power coefficient
  rw [split, split (sample x k 4)]
  simp only [Int.add_mul, Int.mul_add]
  rw [Int.mul_comm (block _ (s+n) m) (block _ s n),
      Int.mul_comm (block _ (s+n) m) (block _ s n)]
  omega

theorem past (x y : Signal) (stop : Nat) (same : ∀ t < stop, x t = y t)
    (k q s n : Nat) (done : s+n ≤ stop) :
    coefficient x k q s n = coefficient y k q s n := by
  unfold coefficient
  induction n with
  | zero => rfl
  | succ n ih =>
    rw [block,block,ih (by omega)]
    simp only [sample,same (s+n) (by omega)]

-- Only complete windows may drive future decisions. When hop < width,
-- frame i is available at i*hop+width, later than the next frame's start.
def choose (x : Signal) (s width a b : Nat) :=
  if power x a s width ≥ power x b s width then a else b

theorem synchronized (x y : Signal) (t s width a b : Nat)
    (same : ∀ j < t, x j = y j) (done : s+width ≤ t) :
    choose x s width a b = choose y s width a b := by
  have eq (k : Nat) : power x k s width = power y k s width := by
    unfold power
    rw [past x y t same k 0 s width done,past x y t same k 4 s width done]
  unfold choose
  rw [eq a, eq b]

def reversal : Signal := fun t =>
  if t < 16 then cosine (4*t) else -cosine (4*t)

def changing : Signal := fun t =>
  if t < 16 then cosine (4*t) else cosine (2*t)

set_option maxHeartbeats 1000000 in
theorem cancellation :
    spectrogram reversal 16 16 0 1024 = 262144 ∧
    spectrogram reversal 16 16 1 1024 = 262144 ∧
    power reversal 1024 0 32 = 0 := by decide +kernel

set_option maxHeartbeats 1000000 in
theorem migration :
    choose changing 0 16 1024 512 = 1024 ∧
    choose changing 16 16 1024 512 = 512 := by decide +kernel

end MinArc.Spectral.TimeFrequency

namespace MinArc.Spectral.TimeFrequency

-- A charge covers the next disjoint coding interval, not the entire
-- analysis window. It can include the transmitted choice and reset costs.
-- Bool denotes one of two policies. The previous policy must summarize all
-- path dependence for this two-state recurrence to price a real coder.
abbrev Charge := Bool → Bool → Nat

def optimum : List Charge → Bool → Nat
  | [], _ => 0
  | c :: rest, prev =>
    min (c prev false + optimum rest false) (c prev true + optimum rest true)

def schedule : List Charge → Bool → List Bool
  | [], _ => []
  | c :: rest, prev =>
    let b := decide (c prev true + optimum rest true < c prev false + optimum rest false)
    b :: schedule rest b

def price : List Charge → Bool → List Bool → Nat
  | c :: rest, prev, b :: tail => c prev b + price rest b tail
  | _, _, _ => 0

theorem lower (cs : List Charge) (prev : Bool) (path : List Bool)
    (full : path.length = cs.length) : optimum cs prev ≤ price cs prev path := by
  induction cs generalizing prev path with
  | nil => simp [optimum]
  | cons c rest ih =>
    cases path with
    | nil => simp at full
    | cons b tail =>
      simp only [List.length_cons, Nat.succ.injEq] at full
      have h := ih b tail full
      cases b <;> simp only [price,optimum] <;> omega

theorem attained (cs : List Charge) (prev : Bool) :
    (schedule cs prev).length = cs.length ∧
    price cs prev (schedule cs prev) = optimum cs prev := by
  induction cs generalizing prev with
  | nil => simp [schedule,price,optimum]
  | cons c rest ih =>
    by_cases h : c prev true + optimum rest true < c prev false + optimum rest false
    · simp only [schedule,h,decide_true,List.length_cons,price,(ih true).1,(ih true).2]
      simp only [optimum]
      exact ⟨trivial, (Nat.min_eq_right (Nat.le_of_lt h)).symm⟩
    · simp only [schedule,h,decide_false,List.length_cons,price,(ih false).1,(ih false).2]
      simp only [optimum]
      exact ⟨trivial, (Nat.min_eq_left (Nat.le_of_not_lt h)).symm⟩

-- Net benefit after charging the complete reader and initial state once.
theorem profitable (cs : List Charge) (prev : Bool) (fixed baseline : Nat) :
    fixed + optimum cs prev < baseline ↔
    ∃ path : List Bool, path.length = cs.length ∧ fixed + price cs prev path < baseline := by
  constructor
  · intro h
    exact ⟨schedule cs prev,(attained cs prev).1,by rw [(attained cs prev).2]; exact h⟩
  · rintro ⟨path, full, h⟩
    have bound := lower cs prev path full
    omega

def charge (a b switchCost : Nat) : Charge := fun prev next =>
  (if next then b else a) + (if prev = next then 0 else switchCost)

-- A 3-byte saving is worth one 2-byte transition at the end, but not
-- two transitions in the middle. The globally optimal schedule stays put.
theorem transitionExample :
    schedule [charge 8 5 2] false = [true] ∧
    schedule [charge 8 5 2, charge 5 10 2] false = [false,false] ∧
    optimum [charge 8 5 2, charge 5 10 2] false = 13 := by decide

end MinArc.Spectral.TimeFrequency

namespace MinArc.Spectral.TimeFrequency

-- Compute both starting costs in one backward pass, with no path enumeration.
def step (c : Charge) (tail : Nat × Nat) : Nat × Nat :=
  (min (c false false + tail.1) (c false true + tail.2),
   min (c true false + tail.1) (c true true + tail.2))

theorem linearPass (cs : List Charge) :
    cs.foldr step (0,0) = (optimum cs false, optimum cs true) := by
  induction cs with
  | nil => rfl
  | cons c rest ih => rw [List.foldr_cons, ih]; rfl

end MinArc.Spectral.TimeFrequency

namespace MinArc.Spectral.TimeFrequency

-- A fixed history length at decision t reads only [t-width,t).
-- None is the warmup state. The same rule can be evaluated at several scales.
def trailing (x : Signal) (t width a b : Nat) : Option Nat :=
  if 0 < width ∧ width ≤ t then some (choose x (t-width) width a b) else none

theorem causalBank (x y : Signal) (t a b : Nat) (widths : List Nat)
    (same : ∀ j < t, x j = y j) :
    widths.map (fun w => trailing x t w a b) =
    widths.map (fun w => trailing y t w a b) := by
  apply List.map_congr_left
  intro w _
  unfold trailing
  split
  · exact congrArg some (synchronized x y t (t-w) w a b same (by omega))
  · rfl

-- Recover the full coherent power from two consecutive frames by retaining
-- both signed quadratures. This bound includes the worst aligned phases.
theorem powerBound (x : Signal) (k s n m : Nat) :
    power x k s (n+m) ≤ 2*(power x k s n + power x k (s+n) m) := by
  have sq (a b : Int) : 2*(a*b) ≤ a*a+b*b := by
    have h : 0 ≤ (a-b)*(a-b) := by
      by_cases pos : 0 ≤ a-b
      · exact Int.mul_nonneg pos pos
      · exact Int.mul_nonneg_of_nonpos_of_nonpos (by omega) (by omega)
    rw [Int.sub_mul,Int.mul_sub,Int.mul_sub,Int.mul_comm b a] at h
    omega
  rw [coherentPower]
  have re := sq (coefficient x k 0 s n) (coefficient x k 0 (s+n) m)
  have im := sq (coefficient x k 4 s n) (coefficient x k 4 (s+n) m)
  simp only [power]
  omega

end MinArc.Spectral.TimeFrequency
