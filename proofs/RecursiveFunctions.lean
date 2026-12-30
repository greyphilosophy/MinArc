import proofs.Functions

namespace MinArc.Functions.Recursive

abbrev Path := List Transform
abbrev Fit := Bytes → List Transform
abbrev Beam := List Path → List Path

def meaning (p : Path) := p.foldl compose identity

theorem append_step (p : Path) (t : Transform) :
    meaning (p ++ [t]) = compose (meaning p) t := by
  simp [meaning]

/-- Fit the next layer on the residual, using the previous composition. -/
def children (fit : Fit) (x : Bytes) (parents : List Path) : List Path :=
  parents.flatMap fun p => (fit ((meaning p).direct x)).map fun f => p ++ [f]

/-- All proposals at one depth, before truncation to the next beam. -/
def level (fit : Fit) (beam : Beam) (x : Bytes) : Nat → List Path
  | 0 => [[]]
  | n+1 =>
    let prior := level fit beam x n
    children fit x (if n == 0 then prior else beam prior)

def menu (fit : Fit) (beam : Beam) (x : Bytes) : Nat → List Path
  | 0 => []
  | n+1 => menu fit beam x n ++ level fit beam x (n+1)

theorem exact_depth (fit : Fit) (beam : Beam) (x : Bytes)
    (subset : ∀ ps p, p ∈ beam ps → p ∈ ps)
    (n : Nat) (p : Path) (h : p ∈ level fit beam x n) : p.length = n := by
  induction n generalizing p with
  | zero => simp [level] at h; simp [h]
  | succ n ih =>
    simp only [level, children, List.mem_flatMap, List.mem_map] at h
    obtain ⟨q, hq, f, _, rfl⟩ := h
    have prev : q ∈ level fit beam x n := by
      split at hq
      · exact hq
      · exact subset _ _ hq
    simp [ih _ prev]

theorem bounded (fit : Fit) (beam : Beam) (x : Bytes)
    (subset : ∀ ps p, p ∈ beam ps → p ∈ ps)
    (n : Nat) (p : Path) (h : p ∈ menu fit beam x n) : p.length ≤ n := by
  induction n with
  | zero => simp [menu] at h
  | succ n ih =>
    rw [menu, List.mem_append] at h
    exact h.elim (fun e => Nat.le.step (ih e))
      (fun e => Nat.le_of_eq (exact_depth fit beam x subset _ _ e))

def search (fit : Fit) (beam : Beam) (x : Bytes) (cost : Transform → Nat) (n : Nat) :=
  choose cost identity ((menu fit beam x n).map meaning)

theorem exact_and_least (fit : Fit) (beam : Beam) (x : Bytes)
    (cost : Transform → Nat) (n : Nat) :
    let t := search fit beam x cost n
    t.undo (t.direct x) = x ∧ cost t ≤ cost identity ∧
    ∀ p ∈ menu fit beam x n, cost t ≤ cost (meaning p) := by
  have h := (best cost identity ((menu fit beam x n).map meaning)).2
  exact ⟨Transform.correct _ _, h _ (by simp), fun p hp =>
    h _ (List.mem_cons_of_mem _ (List.mem_map.mpr ⟨p, hp, rfl⟩))⟩

theorem deeper (fit : Fit) (beam : Beam) (x : Bytes)
    (cost : Transform → Nat) (n : Nat) :
    cost (search fit beam x cost (n+1)) ≤ cost (search fit beam x cost n) := by
  apply (best cost identity ((menu fit beam x (n+1)).map meaning)).2
  have old := (best cost identity ((menu fit beam x n).map meaning)).1
  rw [menu, List.map_append]
  exact List.mem_append_left _ old

#print axioms bounded
#print axioms exact_and_least
#print axioms deeper
end MinArc.Functions.Recursive

namespace MinArc.Functions.Recursive
abbrev Signal := Nat → UInt8

def delay (d : Nat) (x : Signal) (i : Nat) : UInt8 :=
  if d ≤ i then x (i-d) else 0

def difference (d : Nat) (x : Signal) (i : Nat) : UInt8 :=
  x i ^^^ delay d x i

def high (k : Nat) (x : Signal) (i : Nat) : UInt8 :=
  x i - 128 * delay k x i

private theorem delay_delay (d k : Nat) (x : Signal) (i : Nat) :
    delay d (delay k x) i = delay (d+k) x i := by
  simp only [delay]
  by_cases h : d ≤ i
  · rw [if_pos h, show i-d-k = i-(d+k) by omega]
    split <;> split <;> first | rfl | omega
  · rw [if_neg h, if_neg (by omega)]

private theorem delay_high (d k : Nat) (x : Signal) (i : Nat) :
    delay d (high k x) i = delay d x i - 128 * delay (d+k) x i := by
  rw [← delay_delay]
  simp only [delay, high]
  split <;> rfl

private theorem delay_diff (k d : Nat) (x : Signal) (i : Nat) :
    delay k (difference d x) i = delay k x i ^^^ delay (k+d) x i := by
  rw [← delay_delay]
  simp only [delay, difference]
  split <;> rfl

private theorem cancellation (a b c e f g : UInt8) :
    ((a - 128*b) ^^^ (c - 128*e)) -
      128*((b - 128*f) ^^^ (e - 128*g)) = a ^^^ c := by bv_decide

/-- The three layers found on Calgary pages 148 and 153. The result holds
for arbitrary page data, including the initial zero-padded history. -/
theorem sandwich (k d : Nat) (x : Signal) :
    high k (difference d (high k x)) = difference d x := by
  funext i
  rw [high, delay_diff, difference, delay_high, delay_high, delay_high,
      Nat.add_comm d k, high, difference]
  exact cancellation _ _ _ _ _ _

#print axioms sandwich
end MinArc.Functions.Recursive
