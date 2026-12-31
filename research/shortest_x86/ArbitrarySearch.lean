import Std

namespace ArbitrarySearch

abbrev Word := List UInt8
def alphabet := (List.range 256).map UInt8.ofNat

theorem coversByte (x : UInt8) : x ∈ alphabet := by
  exact List.mem_map.mpr ⟨x.toNat,List.mem_range.mpr x.toNat_lt,UInt8.ofNat_toNat⟩

-- Grammar with no instruction allowlist, calling convention or terminal marker.
def programs : Nat → List Word
  | 0 => [[]]
  | n+1 => [] :: (programs n).flatMap (fun p => alphabet.map (fun b => b::p))

theorem complete (n : Nat) (p : Word) : p ∈ programs n ↔ p.length ≤ n := by
  induction n generalizing p with
  | zero => simp [programs]
  | succ n ih =>
    cases p with
    | nil => simp [programs]
    | cons x xs =>
      simp only [programs,List.mem_cons,List.mem_flatMap,List.mem_map]
      constructor
      · rintro (h | ⟨q,h,b,_,e⟩)
        · contradiction
        · cases e
          exact Nat.succ_le_succ ((ih _).mp h)
      · intro h
        exact Or.inr ⟨xs,(ih _).mpr (Nat.le_of_succ_le_succ h),x,coversByte x,rfl⟩

-- A total fuel-bounded interpreter is a parameter. This executable reference
-- definition is exhaustive. The optimized interpreter must separately justify
-- that a region it calls impossible contains no successful program.
def wins (run : Word → Nat → Option Word) (fuel : Nat) (target p : Word) : Bool :=
  run p fuel == some target

def hits (run : Word → Nat → Option Word) (n fuel : Nat) (target : Word) :=
  (programs n).filter (wins run fuel target)

theorem exhaustive (run : Word → Nat → Option Word) (n fuel : Nat) (target p : Word) :
    p ∈ hits run n fuel target ↔ p.length ≤ n ∧ run p fuel = some target := by
  simp [hits,wins,complete]

def cheapest : List Word → Option Word
  | [] => none
  | x::xs =>
    match cheapest xs with
    | none => some x
    | some y => some (if x.length ≤ y.length then x else y)

theorem shortest (xs : List Word) :
    match cheapest xs with
    | none => xs = []
    | some p => p ∈ xs ∧ ∀ q ∈ xs, p.length ≤ q.length := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    simp only [cheapest]
    cases h : cheapest xs with
    | none =>
      rw [h] at ih
      have he : xs = [] := ih
      simp [he]
    | some y =>
      rw [h] at ih
      change y ∈ xs ∧ ∀ q ∈ xs, y.length ≤ q.length at ih
      by_cases e : x.length ≤ y.length
      · simp only [if_pos e]
        refine ⟨List.mem_cons_self,?_⟩
        intro q hq
        rcases List.mem_cons.mp hq with rfl | hq
        · exact Nat.le_refl _
        · exact Nat.le_trans e (ih.2 q hq)
      · simp only [if_neg e]
        refine ⟨List.mem_cons_of_mem _ ih.1,?_⟩
        intro q hq
        rcases List.mem_cons.mp hq with rfl | hq
        · omega
        · exact ih.2 q hq

-- For any deterministic output relation, finitely many short words
-- have finitely many outputs, including when execution is unbounded.
def high (run : Word → Option Nat) : List Word → Nat
  | [] => 0
  | p::ps => max ((run p).getD 0) (high run ps)

theorem highBound (run : Word → Option Nat) (ps : List Word) (p : Word)
    (h : p ∈ ps) : (run p).getD 0 ≤ high run ps := by
  induction ps with
  | nil => contradiction
  | cons a ps ih =>
    rcases List.mem_cons.mp h with h | h
    · subst a
      exact Nat.le_max_left _ _
    · exact Nat.le_trans (ih h) (Nat.le_max_right _ _)

-- Conditional diagonal result for an ideal universal programming language.
-- The closure hypothesis expresses the ability to compile a search for
-- an x whose computed minimum exceeds 2*n, using n input bytes plus
-- a fixed overhead. It is not assumed for bounded Linux machines.
theorem noUniversalOracle (run : Word → Option Nat) (K : Nat → Nat)
    (spec : ∀ x n, K x ≤ n ↔ ∃ p, p.length ≤ n ∧ run p = some x)
    (compileSearch : (∀ n, ∃ x, 2*n < K x) →
       ∃ c, ∀ n, ∃ p x, p.length ≤ n+c ∧ run p = some x ∧ 2*n < K x) :
    False := by
  have beyond : ∀ n, ∃ x, 2*n < K x := by
    intro n
    refine ⟨high run (programs (2*n))+1, ?_⟩
    apply Nat.lt_of_not_ge
    intro h
    obtain ⟨p,hp,hx⟩ := (spec _ _).mp h
    have b := highBound run _ p ((complete _ _).mpr hp)
    rw [hx] at b
    exact Nat.not_succ_le_self _ b
  obtain ⟨c,h⟩ := compileSearch beyond
  obtain ⟨p,x,hp,hx,large⟩ := h c
  have small := (spec x (c+c)).mpr ⟨p,hp,hx⟩
  omega

end ArbitrarySearch

namespace ArbitrarySearch

-- Finite machines do not require an assumed time limit. The state must
-- include EVERY future-relevant quantity, including PC, writable memory,
-- monitor, environment, immutable mapping choices and output position.
-- The transition function can close over the complete input program.
def reaches {S : Type} (step : S → S) (accept : S → Bool) : S → Nat → Bool
  | s, 0 => accept s
  | s, fuel+1 => accept s || reaches step accept (step s) fuel

theorem monotone {S : Type} (step : S → S) (accept : S → Bool) (s : S) (a b : Nat)
    (le : a ≤ b) (win : reaches step accept s a = true) :
    reaches step accept s b = true := by
  induction a generalizing s b with
  | zero =>
    cases b <;> simp_all [reaches]
  | succ a ih =>
    cases b with
    | zero => omega
    | succ b =>
      simp only [reaches,Bool.or_eq_true] at win ⊢
      exact win.imp_right (ih (step s) b (by omega))

-- The remaining list covers every state where a first success might
-- still start. Dropping one state costs one step. If its suffix ever
-- revisits the removed state, that suffix is already a shorter witness.
theorem cut {S : Type} [DecidableEq S] (step : S → S) (accept : S → Bool)
    (remaining : List S) (s : S) (n : Nat)
    (win : reaches step accept s n = true)
    (outside : ∀ x, x ∉ remaining → ∀ j, j < n → reaches step accept x j = false) :
    reaches step accept s remaining.length = true ∨
    ∃ x, x ∉ remaining ∧ reaches step accept x n = true := by
  induction n generalizing remaining s with
  | zero => exact .inl (monotone _ _ _ 0 _ (Nat.zero_le _) win)
  | succ n ih =>
    by_cases present : s ∈ remaining
    · by_cases early : reaches step accept s n = true
      · have outside' : ∀ x, x ∉ remaining → ∀ j, j < n → reaches step accept x j = false :=
          fun x hx j hj => outside x hx j (by omega)
        rcases ih remaining s early outside' with h | ⟨x,hx,e⟩
        · exact .inl h
        · have := outside x hx n (by omega)
          simp_all
      have misses (j : Nat) (le : j ≤ n) : reaches step accept s j = false := by
        cases h : reaches step accept s j with
        | false => rfl
        | true => exact False.elim (early (monotone _ _ _ _ _ le h))
      have out (x : S) (hx : x ∉ remaining.erase s) (j : Nat) (lt : j ≤ n) :
          reaches step accept x j = false := by
        by_cases e : x = s
        · subst x; exact misses j lt
        · exact outside x (fun h => hx ((List.mem_erase_of_ne e).mpr h)) j (by omega)
      have init := misses 0 (Nat.zero_le _)
      simp only [reaches] at init
      simp only [reaches,init,Bool.false_or] at win
      rcases ih (remaining.erase s) (step s) win (fun x hx j hj => out x hx j (by omega))
          with h | ⟨x,hx,e⟩
      · left
        rw [List.length_erase_of_mem present] at h
        have pos : remaining.length ≠ 0 := by
          intro hz
          rw [List.length_eq_zero_iff.mp hz] at present
          contradiction
        have v : reaches step accept s (remaining.length-1+1) = true := by
          simp [reaches,h]
        rwa [Nat.sub_add_cancel (by omega : 1 ≤ remaining.length)] at v
      · have := out x hx n (Nat.le_refl n)
        simp_all
    · exact .inr ⟨s,present,win⟩

theorem completeFinite {S : Type} [DecidableEq S] (states : List S)
    (allStates : ∀ x, x ∈ states) (step : S → S) (accept : S → Bool) (s : S) :
    reaches step accept s states.length = true ↔
    ∃ n, reaches step accept s n = true := by
  refine ⟨fun h => ⟨_,h⟩,?_⟩
  rintro ⟨n,h⟩
  rcases cut step accept states s n h (fun x hx => False.elim (hx (allStates x)))
      with h | ⟨x,hx,_⟩
  · exact h
  · exact False.elim (hx (allStates x))
end ArbitrarySearch
