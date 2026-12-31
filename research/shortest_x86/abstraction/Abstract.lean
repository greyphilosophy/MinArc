import Envelope

namespace NeuralAbstraction

-- One arithmetic byte in units of 2^-24 bit. Fixed includes the
-- charged loader, side channels and the four omitted zero bytes (free).
def unitB : Nat := 134217728
def fixed : Nat := 37467 + 4573 + 18249 + 1080
structure Price where
  packed : Nat
  weights : Nat
  main : Nat

def Price.total (p : Price) := fixed + p.packed + 10 + p.weights + p.main

-- A slot summarizes a fine context. Zero is one admissible correction.
structure Slot where
  zero : Nat
  best : Nat
  actual : Nat
  used : Bool

def Slot.valid (s : Slot) :=
  s.best ≤ s.actual ∧ (s.used = false → s.actual = s.zero)
def Slot.count (s : Slot) := if s.used then 1 else 0
def Slot.excess (ticket : Nat) (s : Slot) := s.zero - (s.best + ticket)

def sum (f : Slot → Nat) (xs : List Slot) := (xs.map f).sum

theorem relaxation (xs : List Slot) (ticket : Nat) (ok : ∀ x ∈ xs, Slot.valid x) :
    sum Slot.best xs ≤ sum Slot.actual xs ∧
    sum Slot.zero xs ≤ sum Slot.actual xs + sum Slot.count xs * ticket +
      sum (Slot.excess ticket) xs := by
  induction xs with
  | nil => simp [sum]
  | cons x xs ih =>
    obtain ⟨best,zero⟩ := ok x (by simp)
    obtain ⟨a,b⟩ := ih (fun y h => ok y (by simp [h]))
    simp only [sum,List.map_cons,List.sum_cons,Slot.count,Slot.excess,Nat.add_mul] at *
    cases h : x.used <;> simp [h] at zero ⊢ <;> omega

def key (history forecast tap : Nat) : Nat :=
  history ^^^ (if tap = 0 then 0 else history >>> tap) ^^^ (forecast >>> 11)

-- A wider index refines a coarser table without changing the forecast.
theorem projection (raw n r : Nat) : raw % (n*r) % n = raw % n :=
  Nat.mod_mod_of_dvd raw ⟨r,rfl⟩

-- Single-context corrections have the same key across every tap.
theorem singleton (h p t : Nat) : key h p t % 1 = key h p 0 % 1 := by
  rw [Nat.mod_one, Nat.mod_one]

-- Charging each child at a fraction of its parent's price is valid even
-- when repeated assignments share a single serialized weight.
theorem splitCharge (support children fan ticket : Nat)
    (multiplicity : children ≤ support * fan) (price : fan * ticket ≤ 3 * unitB) :
    children * ticket ≤ support * 3 * unitB := by
  calc
    _ ≤ support * fan * ticket := Nat.mul_le_mul_right _ multiplicity
    _ = support * (fan * ticket) := Nat.mul_assoc _ _ _
    _ ≤ support * (3 * unitB) := Nat.mul_le_mul_left _ price
    _ = _ := (Nat.mul_assoc _ _ _).symm

structure Band where
  lo : Nat
  hi : Nat
  base : Nat
  best : Nat
  excess : Nat

def Band.fan (b : Band) := 2^(b.hi-b.lo)
def Band.ticket (b : Band) := (3*unitB) / b.fan

def Band.units (b : Band) (sparse : Bool) :=
  if sparse then b.base - b.excess else b.best + ((2^b.lo+1)/2)*unitB

-- All interval and measurement assumptions are explicit. The transcript
-- includes normalized arithmetic splits, termination and byte padding.
def Realizes (b : Band) (sparse : Bool) (bits : Nat) (cost : Price) :=
  ∃ (xs : List Slot) (width paid : Nat),
    (∀ x ∈ xs, x.valid) ∧ b.base = sum Slot.zero xs ∧ b.best = sum Slot.best xs ∧
    b.excess = sum (Slot.excess b.ticket) xs ∧
    QuantEnvelope.Transcript (2^24) width (sum Slot.actual xs) paid ∧
    2^30 ≤ width ∧ paid+2 ≤ cost.main*8 ∧
    (if sparse then ∃ k, cost.weights = k*3 ∧ sum Slot.count xs ≤ k*2^(b.hi-bits)
     else cost.weights = (2^bits+1)/2)

theorem lower (b : Band) (sparse : Bool) (bits : Nat) (cost : Price)
    (range : b.lo ≤ bits) (h : Realizes b sparse bits cost) :
    b.units sparse ≤ (cost.main+cost.weights)*unitB := by
  obtain ⟨xs,w,paid,ok,base,best,excess,tr,hw,pad,form⟩ := h
  have loss := QuantEnvelope.transcriptBound _ _ _ _ _ tr hw pad
  obtain ⟨a,c⟩ := relaxation xs b.ticket ok
  rw [Nat.add_mul]
  cases sparse with
  | false =>
    simp only [Bool.false_eq_true, ↓reduceIte] at form
    have mono := Nat.pow_le_pow_right (by decide : 0 < 2) range
    have le : (2^b.lo+1)/2 ≤ cost.weights := by omega
    have hmul := Nat.mul_le_mul_right unitB le
    simp only [Band.units,Bool.false_eq_true,↓reduceIte,unitB] at *
    omega
  | true =>
    simp only [↓reduceIte] at form
    obtain ⟨k,weight,mult⟩ := form
    have fan : 2^(b.hi-bits) ≤ b.fan :=
      Nat.pow_le_pow_right (by decide) (Nat.sub_le_sub_left range _)
    have split := splitCharge k (sum Slot.count xs) b.fan b.ticket
      (Nat.le_trans mult (Nat.mul_le_mul_left k fan))
      (Nat.mul_div_le _ _)
    rw [weight]
    simp only [Band.units,↓reduceIte,unitB] at *
    omega

-- A proof covers a whole band without pricing its individual assignments.
structure Family where
  tap : Nat
  grid : Nat
  sparse : Bool
  packed : Nat
  bands : List Band

def covers (target packed : Nat) (sparse : Bool) : Nat → List Band → Bool
  | start, [] => decide (start = 18)
  | start, b::bs =>
    decide (start = b.lo ∧ b.lo ≤ b.hi ∧ b.hi < 18 ∧
      (target-1)*unitB < (fixed+packed+10)*unitB + b.units sparse) &&
    covers target packed sparse (b.hi+1) bs

theorem abstracted (target packed : Nat) (sparse : Bool) (bs : List Band)
    (bits start : Nat) (lo : start ≤ bits) (hi : bits < 18)
    (closed : covers target packed sparse start bs = true) :
    ∃ b ∈ bs, b.lo ≤ bits ∧ bits ≤ b.hi ∧
      (target-1)*unitB < (fixed+packed+10)*unitB + b.units sparse := by
  induction bs generalizing start with
  | nil => simp [covers] at closed; omega
  | cons b bs ih =>
    simp only [covers,Bool.and_eq_true,decide_eq_true_eq] at closed
    by_cases le : bits ≤ b.hi
    · exact ⟨b,by simp,by omega,le,closed.1.2.2.2⟩
    obtain ⟨v,m,h⟩ := ih _ (by omega) closed.2
    exact ⟨v,List.mem_cons_of_mem _ m,h⟩

def Member (f : Family) (bits : Nat) (p : Price) :=
  p.packed = f.packed ∧ bits < 18 ∧
  ∀ b ∈ f.bands, b.lo ≤ bits → bits ≤ b.hi → Realizes b f.sparse bits p

theorem familyBound (f : Family) (target bits : Nat) (p : Price)
    (closed : covers target f.packed f.sparse 0 f.bands = true)
    (member : Member f bits p) : target ≤ p.total := by
  obtain ⟨b,m,lo,hi,cut⟩ := abstracted _ _ _ _ bits _ (Nat.zero_le _) member.2.1 closed
  have h := lower b _ _ _ lo (member.2.2 b m lo hi)
  rw [← member.1] at cut
  unfold Price.total
  unfold unitB at h cut
  omega

-- A new representation may share the semantic bound if it maps back
-- to a covered candidate at no higher total cost. Alternatives with
-- cheaper unaccounted readers cannot use this theorem.
theorem transfer {A B : Type} (ok : A → Prop) (valid : B → Prop)
    (ca : A → Nat) (cb : B → Nat) (floor : Nat)
    (lower : ∀ x, ok x → floor ≤ ca x)
    (sim : ∀ y, valid y → ∃ x, ok x ∧ ca x ≤ cb y) :
    ∀ y, valid y → floor ≤ cb y := by
  intro y h
  obtain ⟨x,hx,cheap⟩ := sim y h
  exact Nat.le_trans (lower x hx) cheap

-- The first strict improvement after a closure must use an extension.
theorem expand (old fresh : Nat → Prop) (limit : Nat)
    (closed : ∀ x, old x → limit ≤ x) (x : Nat)
    (search : old x ∨ fresh x) (win : x < limit) : fresh x :=
  search.resolve_left (fun h => Nat.not_lt_of_le (closed x h) win)

def routes : List (Nat × Nat × Bool) :=
  (List.range 9).flatMap fun t => [1,4,16].flatMap fun g => [(t,g,false),(t,g,true)]

def checkBook (fs : List Family) (target : Nat) :=
  decide (fs.map (fun f => (f.tap,f.grid,f.sparse)) = routes) &&
  fs.all (fun f => covers target f.packed f.sparse 0 f.bands)

def Candidate (fs : List Family) (cost : Nat) :=
  ∃ f ∈ fs, ∃ bits p, Member f bits p ∧ cost = p.total

theorem bookBound (fs : List Family) (target : Nat) (h : checkBook fs target = true) :
    ∀ x, Candidate fs x → target ≤ x := by
  intro x hx
  obtain ⟨f,m,bits,p,mem,rfl⟩ := hx
  exact familyBound _ _ _ _ (List.all_eq_true.mp (Bool.and_eq_true _ _ |>.mp h).2 f m) mem

end NeuralAbstraction
