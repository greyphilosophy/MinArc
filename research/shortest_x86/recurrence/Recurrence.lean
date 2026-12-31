import Init

namespace Recurrence

-- A productive loop returns to its control state but appends a block.
def emit (step : S → S × List Bool) : Nat → S → S × List Bool
  | 0, s => (s, [])
  | n+1, s =>
    let t := step s
    let u := emit step n t.1
    (u.1, t.2 ++ u.2)

theorem productive (step : S → S × List Bool) (s : S) (w : List Bool)
    (returns : step s = (s,w)) (n : Nat) :
    emit step n s = (s, (List.replicate n w).flatten) := by
  induction n with
  | zero => simp [emit]
  | succ n ih => simp [emit, returns, ih, List.replicate_succ]

-- Two predictors may share their state representation only when the
-- observed output and the next related state agree for every input.
def observe (out : S → A) (step : S → Bool → S) (s : S) : List Bool → List A
  | [] => []
  | b::bs => out s :: observe out step (step s b) bs

theorem merge (out : S → A) (next : S → Bool → S)
    (rel : S → S → Prop)
    (same : ∀ s t, rel s t → out s = out t)
    (closed : ∀ s t, rel s t → ∀ b, rel (next s b) (next t b))
    (s t : S) (eqv : rel s t) (bits : List Bool) :
    observe out next s bits = observe out next t bits := by
  induction bits generalizing s t with
  | nil => rfl
  | cons b bs ih =>
    simp only [observe, same s t eqv, ih _ _ (closed s t eqv b)]

-- The finite low-bit suffix evolves independently of discarded high bits.
theorem project (h b m : Nat) :
    (2*(h%m)+b)%m = (2*h+b)%m := by
  rw [Nat.add_mod, Nat.mul_mod, Nat.mod_mod]
  rw [Nat.add_mod (2*h) b m, Nat.mul_mod 2 h m]

theorem phase (i d k : Nat) : (i % (k*d)) % d = i % d :=
  Nat.mod_mod_of_dvd i (Nat.dvd_mul_left d k)

theorem residual (guess y : Bool) : xor guess (xor guess y) = y := by
  cases guess <;> cases y <;> rfl

-- A corrected forecast alters the coding interval only. If the coder
-- inverts at that forecast, both sides follow the same adaptive path.
def encode (put : S → Bool → A) (next : S → Bool → S) (s : S) : List Bool → List A
  | [] => []
  | b::bs => put s b :: encode put next (next s b) bs

def decode (get : S → A → Bool) (next : S → Bool → S) (s : S) : List A → List Bool
  | [] => []
  | x::xs => get s x :: decode get next (next s (get s x)) xs

theorem roundtrip (put : S → Bool → A) (get : S → A → Bool)
    (next : S → Bool → S) (inv : ∀ s b, get s (put s b) = b)
    (s : S) (bits : List Bool) :
    decode get next s (encode put next s bits) = bits := by
  induction bits generalizing s with
  | nil => rfl
  | cons b bs ih => simp [encode, decode, inv, ih]

def select (base : Nat) : List Nat → Nat
  | [] => base
  | x::xs => min x (select base xs)

theorem retain (base : Nat) (xs : List Nat) : select base xs ≤ base := by
  induction xs with
  | nil => exact Nat.le_refl _
  | cons x xs ih => exact Nat.le_trans (Nat.min_le_right _ _) ih

theorem minimum (base x : Nat) (xs : List Nat) (mem : x ∈ xs) :
    select base xs ≤ x := by
  induction xs with
  | nil => simp at mem
  | cons a xs ih =>
    rcases List.mem_cons.mp mem with h | h
    · subst x
      exact Nat.min_le_left _ _
    · exact Nat.le_trans (Nat.min_le_right _ _) (ih h)

end Recurrence

namespace Recurrence

-- An eight-entry lookup expanded from the shorter word is exactly the
-- scalar reader for an arbitrary number of decisions, not just one byte.
def expand (word : Nat → Bool) (period : Nat) (i : Nat) : Bool :=
  word ((i%8)%period)

theorem expansion (word : Nat → Bool) (d i : Nat) (h : d ∣ 8) :
    expand word d i = word (i%d) := by
  unfold expand
  rw [Nat.mod_mod_of_dvd i h]

-- Projecting a whole sequence gives the same low history as updating a
-- bounded register. The modulus is mask+1 in the emitted program.
def history (x : Nat) : List Bool → Nat
  | [] => x
  | b::bs => history (2*x+b.toNat) bs

def small (m x : Nat) : List Bool → Nat
  | [] => x
  | b::bs => small m ((2*x+b.toNat)%m) bs

theorem suffix (m x : Nat) (bs : List Bool) :
    small m (x%m) bs = history x bs % m := by
  induction bs generalizing x with
  | nil => rfl
  | cons b bs ih =>
    simp only [small, history, project, ih]

-- A learned lane can select one of two rows in a projected context.
theorem capacity (h m bucket buckets lane banks : Nat)
    (hh : h < m) (hb : bucket < buckets) (hl : lane < banks) :
    (h*buckets+bucket)*banks+lane < m*buckets*banks := by
  have strict : h*buckets+bucket < m*buckets := by
    have a := Nat.mul_le_mul_right buckets hh
    rw [Nat.succ_mul] at a
    omega
  have a := Nat.mul_le_mul_right banks strict
  rw [Nat.succ_mul] at a
  omega

theorem joint (h miss lane : Nat) (a : h < 4) (b : miss < 2) (c : lane < 2) :
    4*h + 2*miss + lane < 16 := by omega

theorem attained (base : Nat) (xs : List Nat) :
    select base xs ∈ base :: xs := by
  induction xs with
  | nil => simp [select]
  | cons a xs ih =>
    by_cases h : a ≤ select base xs
    · simp [select, Nat.min_eq_left h]
    · rw [select, Nat.min_eq_right (Nat.le_of_not_ge h)]
      simp only [List.mem_cons] at *
      exact ih.imp_right Or.inr

end Recurrence
