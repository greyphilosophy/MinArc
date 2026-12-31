import proofs.Primitives
namespace MinArc.V1

private def mass (s : State) := s.1.length + (s.2.map List.length).sum

private theorem deltaSize (p : UInt8) (x : Bytes) : (delta p x).length = x.length := by
  induction x generalizing p <;> simp_all [delta]

private theorem scanSize (p : UInt8) (x : Bytes) : (scan p x).length = x.length := by
  induction x generalizing p <;> simp_all [scan]

private theorem xorScanSize (p : UInt8) (x : Bytes) : (xorScan p x).length = x.length := by
  induction x generalizing p <;> simp_all [xorScan]

private theorem bitsSize (w : Bytes) (r : Nat) (x : Bytes)
    (h : unrank w r = some x) : x.length = w.length := by
  induction w generalizing r x with
  | nil => simp [unrank] at h; simp [← h.2]
  | cons a w ih =>
    simp only [unrank, Option.map_eq_some'] at h
    obtain ⟨z,hz,rfl⟩ := h
    simp [ih _ _ hz]

private theorem growth (op : UInt8) (s t : State) (h : step op s = some t) :
    t.1.length ≤ mass s ∧ mass t ≤ mass s + s.1.length := by
  rcases s with ⟨x,st⟩
  unfold step at h
  dsimp only at h
  split at h <;> try unfold pairOp at h
  all_goals
    repeat' first | split at h | contradiction
  all_goals
    try
      rw [Option.map_eq_some'] at h
      obtain ⟨z,hz,h⟩ := h
      have size := bitsSize _ _ _ hz
  all_goals
    try replace h := Option.some.inj h
    subst t
    try simp only [Prod.mk.injEq] at *; obtain ⟨rfl,rfl⟩ := ‹_ ∧ _›
    simp [mass, deltaSize, scanSize, xorScanSize, List.length_zipWith] <;>
      (first | omega | split <;> omega)

-- Active length at budget n, total live length at budget n-1.
def capacity : Nat → Nat
  | 0 | 1 => 0
  | n+2 => max (capacity n + capacity (n+1)) (if n = 0 then 1 else 255)

private theorem addCap (n : Nat) :
    capacity n + capacity (n+1) ≤ capacity (n+2) := by
  rw [capacity]; exact Nat.le_max_left _ _

theorem capMono (n : Nat) : capacity n ≤ capacity (n+1) := by
  cases n with
  | zero => decide
  | succ n => have := addCap n; (simp +arith only [Nat.add_assoc] at * <;> omega)

private theorem capBig (n : Nat) : 255 ≤ capacity (n+3) := by
  rw [capacity]; simp; exact Nat.le_max_right _ _

private theorem capByte (n : Nat) : capacity n + 1 ≤ capacity (n+2) := by
  match n with
  | 0 | 1 => decide
  | n+2 => have := capBig n; have := addCap (n+2); (simp +arith only [Nat.add_assoc] at * <;> omega)

private theorem capRun (n : Nat) : capacity n + 255 ≤ capacity (n+3) := by
  match n with
  | 0 => decide
  | n+1 =>
    have := capBig n
    have := addCap (n+2)
    have := capMono (n+1)
    (simp +arith only [Nat.add_assoc] at * <;> omega)

private theorem capLit (n : Nat) : n ≤ capacity (n+1) := by
  induction n with
  | zero => decide
  | succ n ih =>
    match n with
    | 0 | 1 => decide
    | n+2 =>
      have := addCap (n+2)
      have := capByte n
      (simp +arith only [Nat.add_assoc] at * <;> omega)

theorem execCapacity (p : Bytes) (t : State) (ok : exec p = some t) :
    t.1.length ≤ capacity p.length ∧ mass t ≤ capacity (p.length+1) := by
  suffices ∀ n, ∀ p : Bytes, p.length = n → ∀ t, exec p = some t →
      t.1.length ≤ capacity p.length ∧ mass t ≤ capacity (p.length+1) from this _ p rfl t ok
  intro n
  induction n using Nat.strongRecOn with
  | ind n ih =>
    intro p eq t ok
    subst n
    cases p with
    | nil =>
      change some ([], []) = some t at ok
      cases ok; decide
    | cons op p =>
      by_cases a : op = 0
      · subst op
        change some (p, []) = some t at ok
        cases ok
        simpa [mass] using And.intro (capLit p.length) (Nat.le_trans (capLit p.length) (capMono _))
      by_cases b : op = 1
      · subst op
        cases p with
        | nil => contradiction
        | cons v p =>
          rw [byte_exec, Option.map_eq_some'] at ok
          obtain ⟨⟨xs,st⟩,h,rfl⟩ := ok
          have z := ih p.length (by simp <;> omega) p rfl _ h
          simp only [mass, List.length_cons] at *
          have := capByte p.length
          have := capByte (p.length+1)
          (simp +arith only [Nat.add_assoc] at * <;> omega)
      by_cases c : op = 2
      · subst op
        match p with
        | [] | [_] => contradiction
        | n :: v :: p =>
          rw [run_exec, Option.map_eq_some'] at ok
          obtain ⟨⟨xs,st⟩,h,rfl⟩ := ok
          have z := ih p.length (by simp <;> omega) p rfl _ h
          simp only [mass, List.length_cons, List.length_append, List.length_replicate] at *
          have := capRun p.length
          have := capRun (p.length+1)
          have := n.toNat_lt
          (simp +arith only [Nat.add_assoc] at * <;> omega)
      rw [exec_op _ _ a b c, Option.bind_eq_some] at ok
      obtain ⟨s,h,k⟩ := ok
      have := ih p.length (by simp <;> omega) p rfl _ h
      have := growth _ _ _ k
      have := addCap p.length
      simp only [List.length_cons]
      (simp +arith only [Nat.add_assoc] at * <;> omega)

theorem decodeCapacity (p x : Bytes) (ok : decode p = some x) :
    x.length ≤ capacity p.length := by
  unfold decode at ok
  split at ok <;> try contradiction
  cases ok
  exact (execCapacity p _ ‹_›).1

-- A linear-time evaluator, with both consecutive bounds available.
def capPair : Nat → Nat × Nat
  | 0 => (0,0)
  | n+1 =>
    let (a,b) := capPair n
    (b, max (a+b) (if n = 0 then 1 else 255))

theorem pairCorrect (n : Nat) : capPair n = (capacity n, capacity (n+1)) := by
  induction n with
  | zero => rfl
  | succ n ih => rw [capPair, ih]; rfl

theorem excludeBudget (p x : Bytes) (k : Nat) (h : (capPair k).1 < x.length)
    (ok : decode p = some x) : k < p.length := by
  rw [pairCorrect] at h
  have mono : ∀ {a b : Nat}, a ≤ b → capacity a ≤ capacity b := by
    intro a b le
    induction le with
    | refl => exact Nat.le_refl _
    | step _ ih => exact Nat.le_trans ih (capMono _)
  exact Nat.lt_of_not_ge fun le => Nat.not_lt_of_ge
    (Nat.le_trans (decodeCapacity _ _ ok) (mono le)) h

example (p x : Bytes) (size : x.length = 3141622) (ok : decode p = some x) :
    24 ≤ p.length := by
  apply excludeBudget p x 23 _ ok
  rw [size]
  decide

-- A potential on suffixes certifies every path in the byte/run/literal grammar.
inductive PrefixCost : Bytes → Nat → Prop where
  | eof : PrefixCost [] 0
  | literal (x : Bytes) : PrefixCost x (x.length+1)
  | byte (b : UInt8) {x k} : PrefixCost x k → PrefixCost (b :: x) (k+2)
  | run (b n : UInt8) {x k} : PrefixCost x k →
      PrefixCost (List.replicate n.toNat b ++ x) (k+3)

theorem auditLower (d : Bytes → Nat) (done : d [] = 0)
    (lit : ∀ x, d x ≤ x.length+1) (one : ∀ b x, d (b::x) ≤ d x + 2)
    (run : ∀ (b n : UInt8) x, d (List.replicate n.toNat b ++ x) ≤ d x + 3)
    {x k} (path : PrefixCost x k) : d x ≤ k := by
  induction path with
  | eof => exact Nat.le_of_eq done
  | literal x => exact lit x
  | byte b _ ih => exact Nat.le_trans (one b _) (Nat.add_le_add_right ih 2)
  | run b n _ ih => exact Nat.le_trans (run b n _) (Nat.add_le_add_right ih 3)

theorem prefixWitness {x k} (path : PrefixCost x k) :
    ∃ p : Bytes, p.length = k ∧ exec p = some (x, []) := by
  induction path with
  | eof => exact ⟨[],rfl,rfl⟩
  | literal x => exact ⟨0 :: x,rfl,rfl⟩
  | byte b _ ih =>
    obtain ⟨p,rfl,h⟩ := ih
    exact ⟨1 :: b :: p,rfl,by rw [byte_exec,h]; rfl⟩
  | run b n _ ih =>
    obtain ⟨p,rfl,h⟩ := ih
    exact ⟨2 :: n :: b :: p,rfl,by rw [run_exec,h]; rfl⟩

end MinArc.V1
