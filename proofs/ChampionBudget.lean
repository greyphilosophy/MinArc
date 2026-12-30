import proofs.Length

namespace MinArc.V1.Champion

/-- First full-range comparison in the pinned reader's Zs::E. -/
def first (c z : Nat) : Bool := decide (4294967295 * c / 65536 < z)

/-- The two constant four-byte words have identical residues in either byte
order, but the range decoder separates them at every interior split. -/
theorem no_direct_pop (c : Nat) (lo : 0 < c) (hi : c < 65536)
    (w : UInt8) (label : Bool → Bool) :
    ¬ ∀ z : Nat, z ≤ 4294967295 → label (popRank w z).1 = first c z := by
  intro h
  have e : (popRank w 0).1 = (popRank w 4294967295).1 := by
    simp [popRank]
  have eq := congrArg label e
  rw [h 0 (by decide), h 4294967295 (by decide)] at eq
  have lt : 4294967295 * c / 65536 < 4294967295 := by omega
  simp [first, lt] at eq

def mass (s : State) := s.1.length + (s.2.map List.length).sum

private theorem sizes (x : Bytes) (p : UInt8) :
    (delta p x).length = x.length ∧ (scan p x).length = x.length ∧
    (xorScan p x).length = x.length := by
  induction x generalizing p with
  | nil => simp [delta, scan, xorScan]
  | cons b xs ih =>
    simp [delta, scan, xorScan, (ih b).1, (ih (b+p)).2.1, (ih (b ^^^ p)).2.2]

private theorem bitCount (ws : Bytes) (r : Nat) (ys : Bytes)
    (h : unrank ws r = some ys) : ys.length = ws.length := by
  induction ws generalizing r ys with
  | nil => simp [unrank] at h; simp [h.2]
  | cons w ws ih =>
    simp only [unrank, Option.map_eq_some'] at h
    obtain ⟨xs, ok, rfl⟩ := h
    simp [ih _ _ ok]

private theorem pair (f : UInt8 → UInt8 → UInt8) (s t : State)
    (h : pairOp f s = some t) : mass t ≤ mass s := by
  rcases s with ⟨x, _ | ⟨y, st⟩⟩
  · simp [pairOp] at h
  simp only [pairOp] at h
  split at h <;> simp at h
  subst t
  simp [mass]; omega

def copied (op : UInt8) (s : State) := if op.toNat = 3 then s.1.length else 0

theorem step_bound (op : UInt8) (s t : State) (h : step op s = some t) :
    mass t ≤ mass s + copied op s := by
  rcases s with ⟨x, st⟩
  obtain ⟨hd, hs, hx⟩ := sizes x 0
  simp only [step] at h
  split at h
  all_goals try exact Nat.le_trans (pair _ _ _ h) (Nat.le_add_right _ _)
  all_goals try simp only [Option.some.injEq] at h; subst t; simp [mass, copied, *, Nat.add_assoc] <;> omega
  all_goals try contradiction
  all_goals cases st with
    | nil => contradiction
    | cons y st =>
      try simp only [Option.map_eq_some', Option.some.injEq] at h
      first
      | obtain ⟨bits, ok, rfl⟩ := h; simp [mass, bitCount _ _ _ ok]; omega
      | subst t; simp [mass]; omega
      | cases st <;> simp at h <;> subst t <;> simp [mass] <;> split <;> omega
      | split at h <;> simp at h <;> subst t <;> simp [mass] <;> omega

/-- Charge actual live bytes duplicated, including copies later discarded. -/
def copies (d : Bytes) : List Frame → Nat
  | [] => 0
  | f :: fs => copies d fs + match f with
    | .apply op _ _ _ => copied op ((exec (context fs (literal d))).getD ([], []))
    | _ => 0

theorem capacity (fs : List Frame) (d : Bytes) (t : State)
    (h : exec (context fs (literal d)) = some t) :
    mass t + 85 * (d.length + 1) ≤
      d.length + 85 * (context fs (literal d)).length + copies d fs := by
  induction fs generalizing t with
  | nil =>
    change some (d, []) = some t at h
    cases h
    simp [mass, context, literal, copies]
  | cons f fs ih =>
    change exec (wrap f (context fs (literal d))) = some t at h
    change _ ≤ d.length + 85 * (wrap f (context fs (literal d))).length + _
    cases hs : exec (context fs (literal d)) with
    | none =>
      cases f with
      | byte b => simp [wrap, byte_exec, hs] at h
      | run n b => simp [wrap, run_exec, hs] at h
      | apply op a b c => simp [wrap, exec_op op _ a b c, hs] at h
    | some s =>
      have bound := ih s hs
      cases f with
      | byte b =>
        simp [wrap, byte_exec, hs] at h
        subst t
        simp [copies, mass, wrap] at bound ⊢
        omega
      | run n b =>
        simp [wrap, run_exec, hs] at h
        subst t
        have := n.toNat_lt
        simp [copies, mass, wrap] at bound ⊢
        omega
      | apply op a b c =>
        simp [wrap, exec_op op _ a b c, hs] at h
        have := step_bound op s t h
        simp [copies, hs, wrap]
        omega

theorem needed (fs : List Frame) (d x : Bytes) (hd : d.length = 498866)
    (hx : x.length = 3141622) (ok : decode (context fs (literal d)) = some x) :
    1534186 + 85 * 511909 ≤ 85 * (context fs (literal d)).length + copies d fs := by
  have h : exec (context fs (literal d)) = some (x, []) := by
    unfold decode at ok
    split at ok <;> simp_all
  have bound := capacity _ _ _ h
  simp [mass, hx, hd] at bound
  omega

theorem no_copy_floor (fs : List Frame) (d x : Bytes) (hd : d.length = 498866)
    (hx : x.length = 3141622) (ok : decode (context fs (literal d)) = some x)
    (nc : copies d fs = 0) : 529959 ≤ (context fs (literal d)).length := by
  have := needed fs d x hd hx ok
  omega

/-- Ideal frequency semantics only. The frequency at a node can depend on
all preceding decisions. No fresh random source or unbounded retries. -/
inductive Choice where
  | leaf (answer : Bool)
  | node (w : UInt8) (zero one : Choice)

def fraction : Choice → Nat × Nat
  | .leaf answer => (if answer then 1 else 0, 1)
  | .node w zero one =>
    let l := fraction zero
    let r := fraction one
    (freq w false * l.1 * r.2 + freq w true * r.1 * l.2, 257 * l.2 * r.2)

private theorem oddDen (t : Choice) : (fraction t).2 % 2 = 1 := by
  induction t with
  | leaf b => rfl
  | node w l r hl hr =>
    simp only [fraction]
    rw [Nat.mul_mod, Nat.mul_mod 257, hl, hr]

private theorem cancelOdd (n d p : Nat) (odd : d % 2 = 1)
    (h : 2^n ∣ p * d) : 2^n ∣ p := by
  induction n generalizing p with
  | zero => simp
  | succ n ih =>
    rw [Nat.pow_succ, Nat.mul_comm] at h ⊢
    have even : 2 ∣ p * d := Nat.dvd_trans (Nat.dvd_mul_right _ _) h
    have m := Nat.mod_eq_zero_of_dvd even
    rw [Nat.mul_mod, odd] at m
    obtain ⟨q, rfl⟩ := Nat.dvd_of_mod_eq_zero (show p % 2 = 0 by omega)
    rw [Nat.mul_assoc] at h
    exact Nat.mul_dvd_mul_left _ (ih q (Nat.dvd_of_mul_dvd_mul_left (by decide) h))

theorem no_exact_frequency (t : Choice) (c : Nat) (lo : 0 < c) (hi : c < 65536) :
    c * (fraction t).2 ≠ 65536 * (fraction t).1 := by
  intro h
  have dv := cancelOdd 16 _ c (oddDen t) ⟨_, h⟩
  exact Nat.not_le_of_lt hi (Nat.le_of_dvd lo dv)

theorem charged (x : Bytes) (overhead : Nat) :
    (∃ p, decode p = some x ∧ p.length + overhead ≤ 511909) ↔
      overhead ≤ 511909 ∧ fits x (511909 - overhead) = true := by
  rw [fits_iff]
  constructor
  · rintro ⟨p, ok, cost⟩
    exact ⟨by omega, p, ok, by omega⟩
  · rintro ⟨ho, p, ok, cost⟩
    exact ⟨p, ok, by omega⟩

#print axioms no_direct_pop
#print axioms no_exact_frequency
#print axioms needed
#print axioms no_copy_floor
#print axioms charged
end MinArc.V1.Champion

namespace MinArc.V1.Champion

/-- Compare two big-endian bytes against the two bytes of the split.
The last 16 bits of the initial code cannot affect the answer. -/
theorem compare16 (a b r h l : Nat) (hb : b < 256) (hr : r < 65536)
    (hh : h < 256) (hl : l < 256) (pos : 0 < 256*h+l) :
    first (256*h+l) ((256*a+b)*65536+r) =
      decide (2 ≤ (if a < h then 0 else if a = h then 1 else 2) +
        (if b < l then 0 else 1)) := by
  unfold first
  simp only [decide_eq_decide]
  repeat
    first | omega | split

/-- Execution order, before reversal into V1 prefix notation:
duplicate, read byte 0, classify, swap, read byte 1, classify, add, threshold. -/
def splitProgram (h l : UInt8) : Bytes :=
  [14,16,2,2,0,2,2,1,18,5] ++
  [14,16,2,l,0,2,255-l,1,1,1,18,14,1,1,18,16] ++
  [14,16,2,h,0,1,1,2,255-h,2,18,14,1,0,18,3,0]

example (h l : UInt8) : (splitProgram h l).length = 43 := by simp [splitProgram]
#print axioms compare16
end MinArc.V1.Champion
