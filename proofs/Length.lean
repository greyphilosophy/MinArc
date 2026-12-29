import proofs.Primitives
namespace MinArc.V1

-- After two bytes the machine can only have empty vectors or one literal.
private def emptyStates (s : Option State) : Prop :=
  s = none ∨ s = some ([], []) ∨ s = some ([], [[]]) ∨ s = some ([], [[],[]])

private theorem two_exec (a b : UInt8) :
    emptyStates (exec [a,b]) ∨ exec [a,b] = some ([b], []) := by
  by_cases h0 : a = 0
  · subst a; exact Or.inr rfl
  by_cases h1 : a = 1
  · subst a; exact Or.inr rfl
  by_cases h2 : a = 2
  · subst a; exact Or.inl (Or.inl rfl)
  left
  rw [exec_op a [b] h0 h1 h2]
  rcases one_exec b with h | h | h <;> rw [h]
  · exact Or.inl rfl
  · change emptyStates (step a ([], []))
    unfold emptyStates step
    dsimp only
    split <;> decide
  · change emptyStates (step a ([], [[]]))
    unfold emptyStates step
    dsimp only
    split <;> decide

private def width (s : Option Bytes) := (s.getD []).length

private theorem last_step (a b c : UInt8) :
    width (finish ((exec [b,c]).bind (step a))) ≤ 1 := by
  rcases two_exec b c with (h|h|h|h) | h <;> rw [h]
  · exact Nat.zero_le _
  · change width (finish (step a ([], []))) ≤ 1
    unfold step; dsimp only; split <;> decide
  · change width (finish (step a ([], [[]]))) ≤ 1
    unfold step; dsimp only; split <;> decide
  · change width (finish (step a ([], [[],[]]))) ≤ 1
    unfold step; dsimp only; split <;> decide
  · change width (finish (step a ([c], []))) ≤ 1
    unfold step; dsimp only; split <;> simp [width, finish, pairOp, delta, scan, xorScan]

def isRun (x : Bytes) : Bool :=
  decide (x = List.replicate (UInt8.ofNat x.length).toNat (x.headD 0))

theorem three_limit (p x : Bytes) (n : p.length ≤ 3)
    (ok : decode p = some x) (long : 3 ≤ x.length) : isRun x = true := by
  by_cases h : p.length ≤ 2
  · have := tiny p x h ok; omega
  match p with
  | [a,b,c] =>
    change finish (exec [a,b,c]) = some x at ok
    by_cases h0 : a = 0
    · subst a; change some [b,c] = some x at ok; cases ok; simp at long
    by_cases h1 : a = 1
    · subst a
      rw [byte_exec] at ok
      rcases one_exec c with e|e|e <;> rw [e] at ok <;> simp [finish] at ok
      subst x; simp at long
    by_cases h2 : a = 2
    · subst a
      change some (List.replicate b.toNat c ++ []) = some x at ok
      rw [List.append_nil] at ok
      cases ok
      simp only [List.length_replicate] at long
      unfold isRun
      rw [decide_eq_true_eq, List.length_replicate, UInt8.ofNat_toNat]
      generalize b.toNat = m at *
      cases m with
      | zero => omega
      | succ m => rw [List.replicate_succ]; rfl
    rw [exec_op a _ h0 h1 h2] at ok
    have bound := last_step a b c
    rw [ok] at bound
    change x.length ≤ 1 at bound
    omega
  | [] | [_] | [_,_] => simp at h
  | _ :: _ :: _ :: _ :: _ => simp at n

-- Exact for targets that can be encoded in at most three bytes.
def lower (x : Bytes) : Nat :=
  if x.length = 0 then 0 else if x.length = 1 then 2
  else if x.length = 2 ∨ isRun x = true then 3 else 4

theorem lower_sound (p x : Bytes) (h : decode p = some x) : lower x ≤ p.length := by
  unfold lower
  split
  · omega
  · next ne =>
    have two : 2 ≤ p.length := by
      match p with
      | [] => change some [] = some x at h; cases h; contradiction
      | [b] =>
        change finish (exec [b]) = some x at h
        rcases one_exec b with e|e|e <;> rw [e] at h <;> simp [finish] at h
        subst x; contradiction
      | _ :: _ :: _ => simp
    split
    · exact two
    · next ns =>
      have three : 3 ≤ p.length := by
        by_cases short : p.length ≤ 2
        · have := tiny p x short h; omega
        · omega
      split
      · exact three
      · next more =>
        by_cases short : p.length ≤ 3
        · exact False.elim (more (.inr (three_limit p x short h (by omega))))
        · omega

-- Visit byte strings up to the budget lazily, stopping on the first hit.
def possible (test : Bytes → Bool) : Nat → Bool
  | 0 => test []
  | k+1 => test [] || alphabet.any (fun b => possible (fun p => test (b :: p)) k)

theorem possible_iff (test : Bytes → Bool) (k : Nat) :
    possible test k = true ↔ ∃ p : Bytes, test p = true ∧ p.length ≤ k := by
  induction k generalizing test with
  | zero =>
    simp [possible]
  | succ k ih =>
    rw [possible, Bool.or_eq_true, List.any_eq_true]
    constructor
    · rintro (e|⟨b, _, e⟩)
      · exact ⟨[], e, Nat.zero_le _⟩
      · obtain ⟨p, ok, bound⟩ := (ih _).mp e
        exact ⟨b :: p, ok, Nat.succ_le_succ bound⟩
    · rintro ⟨p, ok, bound⟩
      cases p with
      | nil => exact .inl ok
      | cons b p =>
        exact .inr ⟨b, alphabet_complete b, (ih _).mpr ⟨p, ok, Nat.le_of_succ_le_succ bound⟩⟩

-- Try compact witnesses before exhaustive search. Test the actual decoder.
def quick (x : Bytes) : List Bytes :=
  let n := UInt8.ofNat x.length
  let b := x.headD 0
  [[], literal x, [2,n,b], [9,2,n,b]]

def fits (x : Bytes) (k : Nat) : Bool :=
  let test := fun p => decide (decode p = some x)
  if k < lower x then false
  else (quick x).any (fun p => decide (p.length ≤ k) && test p) || possible test k

theorem fits_iff (x : Bytes) (k : Nat) :
    fits x k = true ↔ ∃ p, decode p = some x ∧ p.length ≤ k := by
  unfold fits
  dsimp only
  split
  · next h =>
    constructor
    · intro bad; contradiction
    · rintro ⟨p, ok, bound⟩
      have := lower_sound p x ok
      omega
  · rw [Bool.or_eq_true, List.any_eq_true, possible_iff]
    simp only [Bool.and_eq_true, decide_eq_true_eq]
    constructor
    · rintro (⟨p, _, le, ok⟩|h)
      · exact ⟨p, ok, le⟩
      · exact h
    · exact Or.inr

theorem fits_threshold (x : Bytes) (k : Nat) :
    fits x k = true ↔ (solve x).length ≤ k := by
  rw [fits_iff]
  constructor
  · rintro ⟨p, h, le⟩
    exact Nat.le_trans ((solve_optimal x).2 p h) le
  · exact fun le => ⟨solve x, (solve_optimal x).1, le⟩

def seek (x : Bytes) (k : Nat) : Nat → Nat
  | 0 => k
  | fuel+1 => if fits x k then k else seek x (k+1) fuel

private theorem seek_spec (x : Bytes) (k fuel : Nat)
    (lo : k ≤ (solve x).length) (hi : (solve x).length ≤ k + fuel) :
    seek x k fuel = (solve x).length := by
  induction fuel generalizing k with
  | zero => rw [seek]; omega
  | succ fuel ih =>
    simp only [seek, fits_threshold]
    split
    · omega
    · exact ih _ (by omega) (by omega)

def minLength (x : Bytes) : Nat := seek x (lower x) (x.length + 1 - lower x)

theorem length_agrees (x : Bytes) : minLength x = (solve x).length := by
  have bound : (solve x).length ≤ x.length + 1 := (solve_optimal x).2 _ (universal x)
  exact seek_spec x _ _ (lower_sound _ _ (solve_optimal x).1) (by omega)

def ExactLength (x : Bytes) (n : Nat) : Prop :=
  (∃ p, decode p = some x ∧ p.length = n) ∧
    ∀ q, decode q = some x → n ≤ q.length

theorem exact_length (x : Bytes) : ExactLength x (minLength x) := by
  rw [length_agrees]
  exact ⟨⟨solve x, (solve_optimal x).1, rfl⟩, (solve_optimal x).2⟩

theorem unique_length (x : Bytes) :
    ∃ n, ExactLength x n ∧ ∀ m, ExactLength x m → m = n := by
  obtain ⟨⟨p, ok, eq⟩, least⟩ := exact_length x
  refine ⟨minLength x, exact_length x, ?_⟩
  rintro m ⟨⟨q, ok', eq'⟩, least'⟩
  have := least q ok'
  have := least' p ok
  omega


theorem fits_min (x : Bytes) (k : Nat) : fits x k = true ↔ minLength x ≤ k := by
  rw [length_agrees, fits_threshold]

-- If a witness meets the structural lower bound, no search is required.
theorem tight {x p : Bytes} (ok : decode p = some x) (cost : lower x = p.length) :
    minLength x = p.length := by
  rw [length_agrees]
  exact Nat.le_antisymm ((solve_optimal x).2 p ok)
    (cost ▸ lower_sound (solve x) x (solve_optimal x).1)

private theorem scan_size (p : UInt8) (xs : Bytes) : (scan p xs).length = xs.length := by
  induction xs generalizing p with
  | nil => rfl
  | cons x xs ih => simp [scan, ih]

private theorem nonrun (x y : UInt8) (rest : Bytes) (diff : y ≠ x) :
    isRun (x :: y :: rest) = false := by
  unfold isRun
  rw [decide_eq_false_iff_not]
  generalize (UInt8.ofNat (x :: y :: rest).length).toNat = m
  match m with
  | 0 => simp
  | 1 => simp [List.replicate_succ]
  | k+2 => simp [List.replicate_succ, diff]

-- Repeated addition in UInt8 is modulo 256, including across a wrap.
theorem progression_length (n b : UInt8) (count : 3 ≤ n.toNat) (nz : b ≠ 0) :
    minLength (scan 0 (List.replicate n.toNat b)) = 4 := by
  have witness : decode [9,2,n,b] = some (scan 0 (List.replicate n.toNat b)) := by
    change some (scan 0 (List.replicate n.toNat b ++ [])) = _
    rw [List.append_nil]
  apply tight witness
  have diff : b + b ≠ b := by
    intro h
    have eq := UInt8.add_sub_cancel b b
    rw [h, UInt8.sub_self] at eq
    exact nz eq.symm
  have nr : isRun (scan 0 (List.replicate n.toNat b)) = false := by
    generalize n.toNat = m at *
    match m with
    | 0 | 1 => omega
    | k+2 =>
      rw [List.replicate_succ, List.replicate_succ, scan, scan, UInt8.add_zero]
      exact nonrun _ _ _ diff
  unfold lower
  rw [scan_size, List.length_replicate, nr]
  simp [show n.toNat ≠ 0 by omega, show n.toNat ≠ 1 by omega, show n.toNat ≠ 2 by omega]

#print axioms exact_length
#print axioms unique_length
#print axioms fits_iff
#print axioms progression_length
end MinArc.V1
