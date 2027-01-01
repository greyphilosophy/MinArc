import Std

namespace Hurwitz.Automatic

-- Sizes include the two-byte member prefix and arithmetic termination.
structure Sample where
  n : Nat
  old : Nat
  distinctPairs : Nat
  repeats : Nat

def pairs (s : Sample) := min 4096 s.n - 1

def eligible (s : Sample) : Prop :=
  16 ≤ s.n ∧ s.n ≤ 8388608 ∧ 6 < s.old ∧ s.n < 16*s.old ∧
  pairs s ≤ 8*(pairs s - s.distinctPairs)

instance (s : Sample) : Decidable (eligible s) := by unfold eligible; infer_instance

def modes (s : Sample) : Nat × Nat :=
  if pairs s ≤ 2*s.repeats then (7,4) else (2,3)

structure Work where
  probes : List Nat
  trials : List Nat

def plan (s : Sample) (probe : Nat → Nat) : Work :=
  let (a,b) := modes s
  if eligible s then
    if s.n ≤ 4096 then ⟨[],[a,b]⟩
    else
      let m := if probe a ≤ probe b then a else b
      ⟨[a,b], if probe m * s.n < s.old * 4096 then [m] else []⟩
  else ⟨[],[]⟩

theorem boundedWork (s : Sample) (probe : Nat → Nat) :
    let w := plan s probe
    w.probes.length + w.trials.length ≤ 3 ∧
    (4096 < s.n → w.trials.length ≤ 1) ∧
    (s.n ≤ 4096 → w.probes = [] ∧ w.trials.length ≤ 2) := by
  simp only [plan]
  split
  · split
    · simp_all
    · split <;> split <;> simp_all
  · simp

theorem menu (s : Sample) (probe : Nat → Nat) (m : Nat)
    (h : m ∈ (plan s probe).trials) : m ∈ [1,2,3,4,7,8,15] := by
  simp only [plan] at h
  split at h
  · split at h
    · simp only [List.mem_cons, List.not_mem_nil, or_false] at h
      unfold modes at h
      split at h <;> simp_all <;> omega
    · split at h <;> simp at h <;> rw [h.2] <;> unfold modes <;> split <;> simp
  · simp at h

-- A prefix can only prioritize work. Even a badly misleading prefix
-- cannot authorize replacement. The Boolean records exact replay.
structure Packet where
  bytes : Nat
  verified : Bool

def offer (old p : Packet) :=
  if p.verified && p.bytes < old.bytes then p else old

theorem tie (old p : Packet) (h : old.bytes ≤ p.bytes) :
    offer old p = old := by simp [offer, Nat.not_lt.mpr h]

theorem sound (old : Packet) (xs : List Packet) :
    xs.foldl offer old = old ∨
    ((xs.foldl offer old).verified = true ∧ (xs.foldl offer old).bytes < old.bytes) := by
  induction xs generalizing old with
  | nil => exact Or.inl rfl
  | cons x xs ih =>
    rw [List.foldl_cons]
    unfold offer at *
    split
    · rename_i h
      simp only [Bool.and_eq_true, decide_eq_true_eq] at h
      rcases ih x with he | ⟨hv,hb⟩
      · exact Or.inr (he.symm ▸ h)
      · exact Or.inr ⟨hv, Nat.lt_trans hb h.2⟩
    · exact ih old

def archive (members : List (Packet × List Packet)) (auto : Bool) : Nat :=
  48 + (members.map fun (p,xs) => 40 + (if auto then xs.foldl offer p else p).bytes).sum

theorem noRegression (members : List (Packet × List Packet)) :
    archive members true ≤ archive members false := by
  induction members with
  | nil => exact Nat.le_refl _
  | cons entry xs ih =>
    obtain ⟨old,offers⟩ := entry
    simp [archive] at ih ⊢
    rcases sound old offers with h | ⟨_,h⟩
    · rw [h]; omega
    · omega

-- A small positive case, a strict threshold tie, and Calgary's actual
-- projection. No inference from projected to true full-member price.
example : (plan ⟨75,76,3,0⟩ (fun _ => 0)).trials = [2,3] := by decide
example : (plan ⟨8192,1024,1,4095⟩ (fun _ => 512)).trials = [] := by decide
example : (plan ⟨3141622,621718,663,80⟩
    (fun m => if m = 2 then 2358 else 2498)).trials = [] := by decide

-- Archive bytes including both framing levels, in fixture order.
def measured : List (Nat × Nat × Nat) :=
  [(164,102,102), (1074,1055,1055), (97,97,97), (1245,1245,1245),
   (368,272,272), (2137,2137,2137), (592,467,455), (525,504,504),
   (181,181,176), (408,342,342), (2137,2137,2137), (4223,4223,4223)]

theorem fixturePrices :
    (measured.all fun (b,a,f) => f ≤ a && a ≤ b) = true ∧
    (measured.map Prod.fst).sum = 13151 ∧
    (measured.map (fun x => x.2.1)).sum = 12762 ∧
    (measured.map (fun x => x.2.2)).sum = 12745 := by decide +kernel

end Hurwitz.Automatic
