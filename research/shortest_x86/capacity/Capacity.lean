import Envelope

namespace Capacity

structure Plan where
  state : Nat
  words : Nat
  grow : Bool
  recall : Nat
  readout : Nat
  deriving DecidableEq

def refine (a b c : Nat) :=
  if b < a ∧ b ≤ c then [(32+64)/2,(64+128)/2] else []

def grid := (List.range 8).map (fun i => 8*2^i)
def full : List Plan :=
  ((grid.filter fun n => 32 ≤ n && n ≤ 256).map fun n => ⟨n,n,false,0,n⟩) ++
    [⟨128,32,false,0,128⟩,⟨128,32,true,0,128⟩,⟨64,32,false,16,48⟩,
      ⟨48,48,false,0,48⟩,⟨96,96,false,0,96⟩]

theorem dyadic : grid = [8,16,32,64,128,256,512,1024] := by decide

-- Separate recurrent and lexical rows, with a prefix projection into the latter.
def storage (p : Plan) :=
  4*((131328+256)*p.state + (3*8192+4097)*p.words)

theorem independent (s t a b : Nat) (hs : s ≤ t) (ha : a ≤ b) :
    storage ⟨s,a,false,0,s⟩ ≤ storage ⟨t,b,false,0,t⟩ := by
  simp only [storage]
  omega

-- Errors are observed after prediction. Only completed bytes expose a new stage.
def bump (misses : Nat) (wrong : Bool) :=
  min 196608 (misses + if wrong then 1 else 0)
def active (p : Plan) (latched : Nat) :=
  if p.grow then 32*(1+latched/65536) else p.state

theorem grows (m : Nat) (h : m ≤ 196608) (wrong : Bool) :
    m ≤ bump m wrong ∧ bump m wrong ≤ 196608 := by
  unfold bump
  split <;> omega

theorem safe (p : Plan) (hp : p ∈ full) (old new : Nat)
    (mono : old ≤ new) (cap : new ≤ 196608) :
    p.recall ≤ active p old ∧ p.readout ≤ p.state ∧
    p.words ≤ active p old ∧ active p old ≤ active p new ∧ active p new ≤ p.state := by
  have eq : full = [⟨32,32,false,0,32⟩,⟨64,64,false,0,64⟩,⟨128,128,false,0,128⟩,
      ⟨256,256,false,0,256⟩,⟨128,32,false,0,128⟩,⟨128,32,true,0,128⟩,⟨64,32,false,16,48⟩,
      ⟨48,48,false,0,48⟩,⟨96,96,false,0,96⟩] := by decide
  rw [eq] at hp
  simp only [List.mem_cons,List.not_mem_nil,or_false] at hp
  rcases hp with rfl|rfl|rfl|rfl|rfl|rfl|rfl|rfl|rfl <;> simp [active] <;> omega

structure Growth where
  errors : Nat
  latched : Nat
  deriving DecidableEq

def step (s : Growth) (input : Bool × Bool) : Growth :=
  let e := bump s.errors input.1
  ⟨e, if input.2 then e else s.latched⟩

theorem invariant (s : Growth) (h : s.latched ≤ s.errors ∧ s.errors ≤ 196608)
    (x : Bool × Bool) :
    (step s x).latched ≤ (step s x).errors ∧ (step s x).errors ≤ 196608 := by
  have a := grows s.errors h.2 x.1
  simp only [step]
  split <;> omega

theorem synchronized (a b : Growth) (xs ys : List (Bool × Bool))
    (init : a = b) (events : xs = ys) :
    xs.foldl step a = ys.foldl step b := by rw [init,events]

-- Compare interpolation in width, log2 width and reciprocal width.
-- The residual is descriptive only. It never supplies a lower bound.
def axis (model last i : Nat) :=
  if model = 0 then 2^i-1 else if model = 1 then i else 2^last-2^(last-i)

def estimate (model last lo hi i : Nat) :=
  let n := axis model last last
  let k := axis model last i
  ((n-k)*lo+k*hi)/n

def error (ys : List Nat) (model : Nat) :=
  let last := ys.length-1
  ((List.range ys.length).map fun i =>
    let v := estimate model last (ys.headD 0) (ys.getLast?.getD 0) i
    (ys[i]?.getD 0 - v) + (v - ys[i]?.getD 0)).sum

def fits (ys : List Nat) (m : Nat) :=
  decide (m < 3) && [0,1,2].all (fun k => decide (error ys m ≤ error ys k))

theorem leastError (ys : List Nat) (m : Nat) (h : fits ys m = true)
    (k : Nat) (hk : k < 3) : error ys m ≤ error ys k := by
  have mem : k ∈ [0,1,2] := by simp; omega
  exact of_decide_eq_true (List.all_eq_true.mp (Bool.and_eq_true _ _ |>.mp h).2 k mem)

structure Row where
  plan : Plan
  columns : Bool
  key : Nat
  packed : Nat
  main : Nat
  loss : Nat

def fixed := 37467 + 4573 + 18249 + 1080
def Row.bytes (r : Row) := fixed + r.packed + r.main
def Row.bound (r : Row) := fixed + r.packed + (r.loss + 134217727)/134217728

def Realizes (r : Row) (payload : Nat) :=
  ∃ s paid, QuantEnvelope.Transcript (2^24) s r.loss paid ∧
    2^30 ≤ s ∧ paid+2 ≤ payload*8

theorem floorBound (r : Row) (n : Nat) (h : Realizes r n) :
    r.bound ≤ fixed + r.packed + n := by
  obtain ⟨s,paid,tr,w,pad⟩ := h
  have le := QuantEnvelope.transcriptBound _ _ _ _ _ tr w pad
  unfold Row.bound
  omega

def menu := full.flatMap fun p =>
  [true,false].flatMap fun c => [(p,c,0),(p,c,87)]

def check (rs : List Row) (winner : Nat) :=
  decide (rs.map (fun r => (r.plan,r.columns,r.key)) = menu) &&
  rs.any (fun r => decide (r.bytes = winner)) &&
  rs.all (fun r => decide (r.bound ≤ r.bytes ∧ winner ≤ r.bytes))

def Universe (rs : List Row) (cost : Nat) :=
  ∃ r ∈ rs, ∃ expanded : Bool, cost = r.bytes + if expanded then 18 else 0

theorem certified (rs : List Row) (target : Nat) (ok : check rs target = true) :
    Universe rs target ∧ ∀ c, Universe rs c → target ≤ c := by
  simp only [check,Bool.and_eq_true,List.any_eq_true,List.all_eq_true,
    decide_eq_true_eq] at ok
  obtain ⟨r,m,h⟩ := ok.1.2
  constructor
  · exact ⟨r,m,false,h.symm⟩
  intro c hc
  obtain ⟨a,mem,b,rfl⟩ := hc
  have le := (ok.2 a mem).2
  omega

-- Transfer a measured floor to ANY conforming implementation of this
-- forecast whose non-payload costs are no smaller, even with new padding.
theorem exclude (r : Row) (n other target : Nat) (h : Realizes r n)
    (overhead : fixed + r.packed ≤ other) (cut : target ≤ r.bound) :
    target ≤ other + n := by
  have low := floorBound _ _ h
  omega

end Capacity

namespace Capacity

-- Alternative branch: pay for every independently stored pretrained entry.
-- No claim for entropy coding, weight tying, low rank or implicit online rows.
def explicitWeights (cost : Nat) :=
  ∃ (s w bits other : Nat), 8 ≤ w ∧ w ≤ s ∧ s ≤ 1024 ∧ 4 ≤ bits ∧
    cost = other + ((131584*s + 28673*w)*bits + 7)/8

theorem explicitFloor (cost : Nat) (h : explicitWeights cost) : 641028 ≤ cost := by
  obtain ⟨s,w,b,o,hw,hs,_,hb,rfl⟩ := h
  have a : 1282056 ≤ 131584*s + 28673*w := by omega
  have bnd := Nat.mul_le_mul a hb
  omega

theorem joint (rs : List Row) (target : Nat) (ok : check rs target = true)
    (room : target ≤ 641028) :
    Universe rs target ∧ ∀ c, Universe rs c ∨ explicitWeights c → target ≤ c := by
  obtain ⟨witness,lower⟩ := certified _ _ ok
  exact ⟨witness,fun c h => h.elim (lower c) (fun e => Nat.le_trans room (explicitFloor c e))⟩

end Capacity

namespace Capacity

-- Identification of the best observed prefix score includes refinement.
-- This does not change membership in the complete, priced grammar.
def ranked (rows : List (Nat × Nat)) (w : Nat) :=
  rows.any fun x => decide (x.1 = w) && rows.all fun y => decide (x.2 ≤ y.2)

theorem rankSound (rows : List (Nat × Nat)) (w : Nat) (h : ranked rows w = true) :
    ∃ x ∈ rows, x.1 = w ∧ ∀ y ∈ rows, x.2 ≤ y.2 := by
  simpa only [ranked,List.any_eq_true,List.all_eq_true,Bool.and_eq_true,
    decide_eq_true_eq] using h

end Capacity

namespace Capacity.Deployment

-- This layout appends literal bit fields to the unchanged fixed sections.
-- Zero bits denotes no serialized table. RAM alone contributes nothing.
def floorBytes (p : Plan) (a b : Nat) :=
  fixed + (131584*p.state*a + 28673*p.words*b + 7)/8

def gridCosts : List Nat :=
  full.flatMap fun p => (List.range 4).flatMap fun a =>
    (List.range 4).map fun b => floorBytes p a b

def excluded (limit : Nat) := gridCosts.filter fun n => decide (limit < n)

theorem strict (p : Plan) (a b extra witness optimum : Nat)
    (feasible : optimum ≤ witness) (cut : witness < floorBytes p a b) :
    optimum < floorBytes p a b + extra := by omega

-- A contest score is usable only with an admissibility witness.
inductive Champion | parsons | immediata | szewczyk

def size : Champion → Nat
  | .parsons => 561481
  | .immediata => 513986
  | .szewczyk => 511909

theorem conditionalContest (c : Champion) (optimum n extra : Nat)
    (admissible : optimum ≤ size c) (h : n ∈ excluded (size c)) :
    optimum < n + extra := by
  have hlt : size c < n := of_decide_eq_true (List.mem_filter.mp h).2
  omega

-- Even a one-bit complete snapshot of any full plan exceeds the incumbent.
theorem oneBit (p : Plan) (hp : p ∈ full) :
    569283 < floorBytes p 1 1 := by
  have h : full.all (fun q => decide (569283 < floorBytes q 1 1)) = true := by decide
  exact of_decide_eq_true (List.all_eq_true.mp h p hp)

theorem online (p : Plan) : floorBytes p 0 0 = 61369 := by
  simp [floorBytes, fixed]

end Capacity.Deployment

namespace Capacity.Deployment

-- A conditional comparison for an exact linear interface on the byte-count
-- task. The numerical minor is checked externally, never assumed for a net.
theorem exactOnly (rank width : Nat) (minor : 256 ≤ rank)
    (factor : rank ≤ width) : 256 ≤ width := Nat.le_trans minor factor

theorem narrow : (full.filter (fun p => decide (p.state < 256))).length = 8 := by
  decide

theorem stateBit (p : Plan) (hp : p ∈ full) (a b : Nat) (stored : 1 ≤ a) :
    569283 < floorBytes p a b := by
  have h : full.all (fun q => decide (32 ≤ q.state)) = true := by decide
  have hw : 32 ≤ p.state := of_decide_eq_true (List.all_eq_true.mp h p hp)
  have t := Nat.mul_le_mul (Nat.mul_le_mul_left 131584 hw) stored
  unfold floorBytes fixed
  omega

end Capacity.Deployment

namespace Capacity.Online

open QuantEnvelope

-- Summing pointwise Q24 savings allows arbitrary causal learning and
-- unlimited reuse. Count changed output probabilities, not weight writes.
def changes (xs : List Slot) := (xs.filter Slot.selected).length
def chargeSum (xs : List Slot) := (xs.map Slot.actual).sum
def reference (xs : List Slot) := (xs.map Slot.base).sum
def surplus (xs : List Slot) (price : Nat) :=
  (xs.map fun x => x.base-x.best-price).sum

theorem acquired (xs : List Slot) (price : Nat) :
    reference xs ≤ chargeSum xs + changes xs * price + surplus xs price :=
  support xs price

theorem bounded (xs : List Slot) (limit : Nat) (cap : ∀ x ∈ xs, x.base ≤ limit) :
    reference xs ≤ chargeSum xs + changes xs * limit := by
  unfold reference chargeSum changes
  induction xs with
  | nil => simp
  | cons x xs ih =>
    have hx := cap x (by simp)
    have tail := ih (fun y hy => cap y (by simp [hy]))
    cases e : x.selected <;>
      simp only [List.map_cons, List.sum_cons, List.filter_cons, e, Bool.false_eq_true,
        ↓reduceIte, List.length_cons, Nat.add_mul, Nat.one_mul]
    · rw [x.off e]; omega
    · omega

-- A certificate at any supporting slope excludes the whole support band.
theorem cut (xs : List Slot) (k slope target main reader : Nat)
    (budget : changes xs ≤ k)
    (paid : chargeSum xs ≤ main * 134217728)
    (gap : target * 134217728 + k*slope + surplus xs slope <
           reference xs + (fixed+reader)*134217728) :
    target < fixed + reader + main := by
  have h := acquired xs slope
  have m := Nat.mul_le_mul_right slope budget
  unfold fixed at *
  omega

end Capacity.Online

namespace Capacity.Online
open QuantEnvelope

-- Transfer the change budget to actual terminated arithmetic streams.
theorem archiveCut (xs : List Slot) (k main reader target w paid : Nat)
    (bound : changes xs ≤ k)
    (cap : ∀ x ∈ xs, x.base ≤ 268435456)
    (tr : Transcript (2^24) w (chargeSum xs) paid)
    (norm : 2^30 ≤ w) (pad : paid + 2 ≤ main*8)
    (gap : target*134217728 + k*268435456 <
      reference xs + (fixed+reader)*134217728) :
    target < fixed + reader + main := by
  have h := bounded xs 268435456 cap
  have m := Nat.mul_le_mul_right 268435456 bound
  have t := transcriptBound _ _ _ _ _ tr norm pad
  change chargeSum xs ≤ main*8*16777216 at t
  omega
end Capacity.Online

namespace Capacity.Velocity

-- A forecast is made BEFORE its update. Tick zero cannot use the first
-- update, even if the model changes every coordinate simultaneously.
def firstEffect (period : Nat) := period + 1

theorem cadence : firstEffect 1 = 2 ∧ firstEffect 8 = 9 := by decide

-- At most one new mistake per bit. Even a permanently wrong readout
-- cannot enter the second stage before 65536 observations.
theorem growthDelay (bits misses : Nat) (possible : misses ≤ bits)
    (early : bits < 65536) : 32 * (1 + misses / 65536) = 32 := by omega

-- Bound displacement from the unchanged forecast, not the difference
-- between predictions on different contexts. Rate is in Q15 steps.
theorem drift (distance : Nat → Nat) (rate : Nat)
    (init : distance 0 = 0)
    (step : ∀ t, distance (t+1) ≤ distance t + rate)
    (range : ∀ t, distance t ≤ 32767) (n : Nat) :
    distance n ≤ min 32767 (n*rate) := by
  refine Nat.le_min.mpr ⟨range n, ?_⟩
  induction n with
  | zero => simp [init]
  | succ n ih =>
    rw [Nat.succ_mul]
    exact Nat.le_trans (step n) (Nat.add_le_add_right ih rate)

-- A fixed-coordinate readout changes by the sum of coordinate effects.
-- Each term must bound its own contribution including rounding.
theorem readout (terms : List Nat) (step : Nat)
    (cap : ∀ x ∈ terms, x ≤ step) : terms.sum ≤ terms.length * step := by
  induction terms with
  | nil => simp
  | cons x xs ih =>
    have h := cap x (by simp)
    have t := ih (fun y hy => cap y (by simp [hy]))
    rw [List.sum_cons, List.length_cons, Nat.succ_mul]
    omega

-- Every changed prediction is charged at most its window's Q24 gain.
-- Pairs are (reference charge, candidate charge) on the same coded bit.
def Fits (gain : Nat) (xs : List (Nat × Nat)) :=
  ∀ x ∈ xs, x.1 ≤ x.2 + gain

theorem gainBound (gain : Nat) (xs : List (Nat × Nat)) (h : Fits gain xs) :
    (xs.map Prod.fst).sum ≤ (xs.map Prod.snd).sum + xs.length * gain := by
  induction xs with
  | nil => simp
  | cons x xs ih =>
    have hx := h x (by simp)
    have tail := ih (fun y hy => h y (by simp [hy]))
    simp only [List.map_cons, List.sum_cons, List.length_cons, Nat.succ_mul]
    omega

theorem lateCut (gain same budget main reader target : Nat)
    (xs : List (Nat × Nat)) (fits : Fits gain xs) (time : xs.length ≤ budget)
    (coded : same + (xs.map Prod.snd).sum ≤ main*134217728)
    (gap : target*134217728 + budget*gain <
      same + (xs.map Prod.fst).sum + (fixed + reader)*134217728) :
    target < fixed + reader + main := by
  have h := gainBound gain xs fits
  have m := Nat.mul_le_mul_right gain time
  omega

end Capacity.Velocity

namespace Capacity.Velocity

-- Sum a nonuniform charge envelope over a learning trajectory. No
-- assumption of independent errors or monotone actual predictions.
theorem trajectory (xs : List (Nat × Nat × Nat))
    (h : ∀ x ∈ xs, x.1 ≤ x.2.1 + x.2.2) :
    (xs.map Prod.fst).sum ≤ (xs.map (fun x => x.2.1)).sum +
      (xs.map (fun x => x.2.2)).sum := by
  induction xs with
  | nil => simp
  | cons x xs ih =>
    have hx := h x (by simp)
    have tail := ih (fun y hy => h y (by simp [hy]))
    simp only [List.map_cons, List.sum_cons]
    omega

end Capacity.Velocity
