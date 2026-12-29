import Std

/-! MinArc byte language v1. The entire input is one externally delimited
program. Operations wrap at eight bits. No external state, file or oracle. -/
namespace MinArc.V1

abbrev Bytes := List UInt8
abbrev State := Bytes × List Bytes

def delta (prev : UInt8) : Bytes → Bytes
  | [] => []
  | x :: xs => (x - prev) :: delta x xs

def scan (prev : UInt8) : Bytes → Bytes
  | [] => []
  | x :: xs => (x + prev) :: scan (x + prev) xs

theorem scan_delta (xs : Bytes) (p : UInt8) : scan p (delta p xs) = xs := by
  induction xs generalizing p with
  | nil => rfl
  | cons x xs ih => simp [scan, delta, UInt8.sub_add_cancel, ih]

theorem delta_scan (xs : Bytes) (p : UInt8) : delta p (scan p xs) = xs := by
  induction xs generalizing p with
  | nil => rfl
  | cons x xs ih => simp [scan, delta, UInt8.add_sub_cancel, ih]

def xorScan (prev : UInt8) : Bytes → Bytes
  | [] => []
  | x :: xs => (x ^^^ prev) :: xorScan (x ^^^ prev) xs

def pairOp (f : UInt8 → UInt8 → UInt8) : State → Option State
  | (x, y :: ys) =>
    if x.length = y.length then some (List.zipWith f x y, ys) else none
  | _ => none

-- Binary asymmetric numeral system. The frequency for zero is w+1,
-- that for one is 256-w. Both are positive and sum to 257.
def freq (w : UInt8) (bit : Bool) := if bit then 256 - w.toNat else w.toNat + 1
def offset (w : UInt8) (bit : Bool) := if bit then w.toNat + 1 else 0

def pushRank (w : UInt8) (bit : Bool) (s : Nat) :=
  let f := freq w bit
  257 * (s / f) + (offset w bit + s % f)

def popRank (w : UInt8) (r : Nat) : Bool × Nat :=
  let bit := decide (w.toNat + 1 ≤ r % 257)
  (bit, freq w bit * (r / 257) + (r % 257 - offset w bit))

theorem pop_push (w : UInt8) (bit : Bool) (s : Nat) :
    popRank w (pushRank w bit s) = (bit, s) := by
  have hw : w.toNat < 256 := w.toNat_lt
  have pos : 0 < freq w bit := by unfold freq; split <;> omega
  have rem := Nat.mod_lt s pos
  have lim : offset w bit + s % freq w bit < 257 := by
    cases bit <;> simp [freq, offset] at * <;> omega
  have which : decide (w.toNat + 1 ≤ offset w bit + s % freq w bit) = bit := by
    cases bit <;> simp [freq, offset] at * <;> omega
  have lo : pushRank w bit s % 257 = offset w bit + s % freq w bit := by
    simp only [pushRank]; omega
  have hi : pushRank w bit s / 257 = s / freq w bit := by
    simp only [pushRank]; omega
  unfold popRank
  rw [lo, hi, which]
  simp only [Nat.add_sub_cancel_left, Nat.div_add_mod]

def rank : List (UInt8 × Bool) → Nat
  | [] => 0
  | (w, bit) :: rest => pushRank w bit (rank rest)

def unrank : Bytes → Nat → Option Bytes
  | [], r => if r = 0 then some [] else none
  | w :: ws, r =>
    let (bit, s) := popRank w r
    (unrank ws s).map (fun xs => (if bit then 1 else 0) :: xs)

theorem unrank_rank (xs : List (UInt8 × Bool)) :
    unrank (xs.map Prod.fst) (rank xs) =
      some (xs.map (fun p => if p.2 then 1 else 0)) := by
  induction xs with
  | nil => rfl
  | cons pair xs ih =>
    rcases pair with ⟨w, bit⟩
    simp [unrank, rank, pop_push, ih]

def fromLE : Bytes → Nat
  | [] => 0
  | b :: bs => b.toNat + 256 * fromLE bs

def toLE (n : Nat) : Bytes :=
  if n = 0 then [] else UInt8.ofNat n :: toLE (n / 256)
termination_by n
decreasing_by omega

theorem fromLE_toLE (n : Nat) : fromLE (toLE n) = n := by
  rw [toLE]
  split
  · next h => subst n; rfl
  · rw [fromLE, fromLE_toLE (n / 256)]
    exact Nat.mod_add_div n 256
termination_by n
decreasing_by omega

-- Opcodes 0–2 carry data and are handled by exec.
def step (op : UInt8) (s : State) : Option State :=
  let (x, stack) := s
  match op.toNat with
  | 3 => some (x, x :: stack)
  | 4 => match stack with
    | y :: ys => some (x ++ y, ys)
    | [] => none
  | 5 => pairOp (· + ·) s
  | 6 => pairOp (· ^^^ ·) s
  | 7 => some (x.reverse, stack)
  | 8 => some (delta 0 x, stack)
  | 9 => some (scan 0 x, stack)
  | 10 => some (x.drop 1 ++ x.take 1, stack)
  | 11 => some (x.map (fun (b : UInt8) => b ^^^ (b >>> (1 : UInt8))), stack)
  | 12 => pairOp (· * ·) s
  | 13 => match stack with
    | y :: z :: ys => some (if x.headD 0 = 0 then z else y, ys)
    | _ => none
  | 14 => match stack with
    | y :: ys => if x.all (fun b => b.toNat < y.length)
        then some (x.map (fun b => y.getD b.toNat 0), ys) else none
    | [] => none
  | 15 => some (xorScan 0 x, stack)
  | 16 => match stack with
    | y :: ys => some (y, x :: ys)
    | [] => none
  | 17 => pairOp (· - ·) s
  | 18 => some ([], x :: stack)
  | 19 => match stack with
    | ws :: ys => (unrank ws (fromLE x)).map fun bits => (bits, ys)
    | [] => none
  | _ => none

-- Prefix instructions execute after their remaining program. The recursion
-- consumes at least one byte, including in the bounded run constructor.
def dispatch (op : UInt8) (tail : Bytes) (next : Bytes → Option State) : Option State :=
    if op = 0 then some (tail, [])
    else if op = 1 then
      match tail with
      | b :: p => (next p).map fun (xs, st) => (b :: xs, st)
      | [] => none
    else if op = 2 then
      match tail with
      | n :: b :: p => (next p).map fun (xs, st) =>
        (List.replicate n.toNat b ++ xs, st)
      | _ => none
    else (next tail).bind (step op)

def machine : Nat → Bytes → Option State
  | 0 => fun p => if p.isEmpty then some ([], []) else none
  | fuel + 1 => fun
    | [] => some ([], [])
    | op :: tail => dispatch op tail (machine fuel)

theorem stable (n : Nat) (p : Bytes) (h : p.length ≤ n) :
    machine (n+1) p = machine n p := by
  induction n generalizing p with
  | zero => cases p <;> simp_all [machine]
  | succ n ih =>
    cases p with
    | nil => rfl
    | cons op tail =>
      change dispatch op tail (machine (n+1)) = dispatch op tail (machine n)
      simp only [List.length_cons, Nat.succ_le_succ_iff] at h
      unfold dispatch
      split
      · rfl
      split
      · cases tail with
        | nil => rfl
        | cons b rest => simp only [List.length_cons] at h; simp only [ih rest (by omega)]
      split
      · cases tail with
        | nil => rfl
        | cons b rest =>
          cases rest with
          | nil => rfl
          | cons c r => simp only [List.length_cons] at h; simp only [ih r (by omega)]
      · rw [ih tail h]

def exec (p : Bytes) := machine p.length p

def decode (p : Bytes) : Option Bytes :=
  match exec p with
  | some (x, []) => some x
  | _ => none

def literal (x : Bytes) : Bytes := 0 :: x

theorem universal (x : Bytes) : decode (literal x) = some x := by
  rfl

theorem deterministic {p x y : Bytes} (a : decode p = some x)
    (b : decode p = some y) : x = y := Option.some.inj (a.symm.trans b)

-- Equivalence preserves all live values, not only the final output.
def Equiv (p q : Bytes) := exec p = exec q

theorem exec_op (op : UInt8) (p : Bytes) (a : op ≠ 0) (b : op ≠ 1) (c : op ≠ 2) :
    exec (op :: p) = (exec p).bind (step op) := by
  change dispatch op p (machine p.length) = _
  unfold dispatch
  rw [if_neg a, if_neg b, if_neg c]
  rfl

theorem cancel_reverse (p : Bytes) : Equiv (7 :: 7 :: p) p := by
  unfold Equiv
  change ((exec p).bind (step 7)).bind (step 7) = exec p
  cases exec p with
  | none => rfl
  | some s =>
    rcases s with ⟨xs, st⟩
    change some (xs.reverse.reverse, st) = some (xs, st)
    rw [List.reverse_reverse]

theorem cancel_delta (p : Bytes) : Equiv (9 :: 8 :: p) p := by
  unfold Equiv
  change ((exec p).bind (step 8)).bind (step 9) = exec p
  cases exec p with
  | none => rfl
  | some s =>
    rcases s with ⟨xs, st⟩
    change some (scan 0 (delta 0 xs), st) = some (xs, st)
    rw [scan_delta]

theorem cancel_scan (p : Bytes) : Equiv (8 :: 9 :: p) p := by
  unfold Equiv
  change ((exec p).bind (step 9)).bind (step 8) = exec p
  cases exec p with
  | none => rfl
  | some s =>
    rcases s with ⟨xs, st⟩
    change some (delta 0 (scan 0 xs), st) = some (xs, st)
    rw [delta_scan]

-- A hole is at an instruction boundary, never inside the literal payload.
inductive Frame where
  | byte (b : UInt8)
  | run (n b : UInt8)
  | apply (op : UInt8) (a : op ≠ 0) (b : op ≠ 1) (c : op ≠ 2)

def wrap : Frame → Bytes → Bytes
  | .byte b, p => 1 :: b :: p
  | .run n b, p => 2 :: n :: b :: p
  | .apply op _ _ _, p => op :: p

theorem byte_exec (b : UInt8) (p : Bytes) :
    exec (1 :: b :: p) = (exec p).map (fun (xs, st) => (b :: xs, st)) := by
  change (machine (p.length+1) p).map _ = _
  rw [stable _ _ (Nat.le_refl _)]
  rfl

theorem run_exec (n b : UInt8) (p : Bytes) :
    exec (2 :: n :: b :: p) = (exec p).map
      (fun (xs, st) => (List.replicate n.toNat b ++ xs, st)) := by
  change (machine (p.length+1+1) p).map _ = _
  rw [stable _ _ (by omega), stable _ _ (Nat.le_refl _)]
  rfl

theorem congruent {p q : Bytes} (h : Equiv p q) (f : Frame) :
    Equiv (wrap f p) (wrap f q) := by
  unfold Equiv at *
  cases f with
  | byte b => simp only [wrap, byte_exec, h]
  | run n b => simp only [wrap, run_exec, h]
  | apply op a b c => simp only [wrap, exec_op op _ a b c, h]

def context (fs : List Frame) (p : Bytes) := fs.foldr wrap p

theorem replace_inside {p q : Bytes} (h : Equiv p q) (fs : List Frame) :
    Equiv (context fs p) (context fs q) := by
  induction fs with
  | nil => exact h
  | cons f _ ih => exact congruent ih f

theorem smaller_inside {p q : Bytes} (h : p.length < q.length) (fs : List Frame) :
    (context fs p).length < (context fs q).length := by
  induction fs with
  | nil => exact h
  | cons f rest ih =>
    change (wrap f (context rest p)).length < (wrap f (context rest q)).length
    cases f <;> simp [wrap, ih]

theorem output_eq {p q : Bytes} (h : Equiv p q) : decode p = decode q := by
  unfold decode
  rw [show exec p = exec q from h]

-- Complete finite enumeration of descriptions up to a byte bound.
def alphabet : Bytes := (List.range 256).map UInt8.ofNat

theorem alphabet_complete (b : UInt8) : b ∈ alphabet := by
  exact List.mem_map.mpr ⟨b.toNat, List.mem_range.mpr b.toNat_lt, UInt8.ofNat_toNat⟩

def through : Nat → List Bytes
  | 0 => [[]]
  | n+1 => [] :: alphabet.flatMap (fun b => (through n).map (b :: ·))

theorem through_iff (p : Bytes) (n : Nat) : p ∈ through n ↔ p.length ≤ n := by
  induction n generalizing p with
  | zero => cases p <;> simp [through]
  | succ n ih =>
    cases p with
    | nil => simp [through]
    | cons b p =>
      simp [through, List.mem_flatMap, List.mem_map, alphabet_complete, ih]

abbrev Decoder := Bytes → Option Bytes

def pick (d : Decoder) (x : Bytes) : List Bytes → Bytes → Bytes
  | [], seed => seed
  | p :: ps, seed =>
    pick d x ps (if p.length < seed.length ∧ d p = some x then p else seed)

theorem pick_spec (d : Decoder) (x : Bytes) (ps : List Bytes)
    (seed : Bytes) (valid : d seed = some x) :
    d (pick d x ps seed) = some x ∧
    (pick d x ps seed).length ≤ seed.length ∧
    ∀ q ∈ ps, d q = some x → (pick d x ps seed).length ≤ q.length := by
  induction ps generalizing seed with
  | nil => simp [pick, valid]
  | cons p ps ih =>
    rw [pick]
    split
    · next h =>
      obtain ⟨sound, cost, bound⟩ := ih p h.2
      refine ⟨sound, Nat.le_trans cost (Nat.le_of_lt h.1), ?_⟩
      intro q mem ok
      rcases List.mem_cons.mp mem with rfl | later
      · exact cost
      · exact bound q later ok
    · next h =>
      obtain ⟨sound, cost, bound⟩ := ih seed valid
      refine ⟨sound, cost, ?_⟩
      intro q mem ok
      rcases List.mem_cons.mp mem with rfl | later
      · exact Nat.le_trans cost (Nat.le_of_not_lt (fun lt => h ⟨lt, ok⟩))
      · exact bound q later ok

def Shortest (d : Decoder) (x p : Bytes) : Prop :=
  d p = some x ∧ ∀ q, d q = some x → p.length ≤ q.length

-- Only programs strictly shorter than the literal need to be searched.
def encode (x : Bytes) := pick decode x (through x.length) (literal x)

theorem optimal (x : Bytes) : Shortest decode x (encode x) := by
  obtain ⟨sound, cost, bound⟩ :=
    pick_spec decode x (through x.length) (literal x) (universal x)
  refine ⟨sound, ?_⟩
  intro q ok
  by_cases h : q.length ≤ x.length
  · exact bound q ((through_iff q _).mpr h) ok
  · exact Nat.le_trans cost (show x.length + 1 ≤ q.length by omega)

theorem roundtrip (x : Bytes) : decode (encode x) = some x := (optimal x).1

theorem literal_bound (x : Bytes) : (encode x).length ≤ x.length + 1 :=
  (optimal x).2 _ (universal x)

theorem extension {old new : Decoder} {x p q : Bytes}
    (keep : ∀ w y, old w = some y → new w = some y)
    (a : Shortest old x p) (b : Shortest new x q) : q.length ≤ p.length :=
  b.2 p (keep p x a.1)

theorem irreducible {x p : Bytes} (h : Shortest decode x p)
    (q : Bytes) (eq : Equiv p q) : p.length ≤ q.length :=
  h.2 q ((output_eq eq).symm.trans h.1)

-- A nontrivial optimum without evaluating the brute-force specification.
private theorem one_exec (b : UInt8) :
    exec [b] = none ∨ exec [b] = some ([], []) ∨ exec [b] = some ([], [[]]) := by
  by_cases h0 : b = 0
  · subst b; exact Or.inr (Or.inl rfl)
  by_cases h1 : b = 1
  · subst b; exact Or.inl rfl
  by_cases h2 : b = 2
  · subst b; exact Or.inl rfl
  rw [exec_op b [] h0 h1 h2]
  change step b ([], []) = none ∨ step b ([], []) = some ([], []) ∨
    step b ([], []) = some ([], [[]])
  unfold step
  dsimp only
  split <;> decide

private def finish : Option State → Option Bytes
  | some (x, []) => some x
  | _ => none

private theorem tiny (p x : Bytes) (small : p.length ≤ 2)
    (ok : decode p = some x) : x.length ≤ 1 := by
  have short : ∀ t : Option Bytes, (t = none ∨ t = some []) → t = some x → x.length ≤ 1 := by
    rintro t (rfl|rfl) eq <;> simp_all
  change finish (exec p) = some x at ok
  match p with
  | [] => exact short _ (Or.inr rfl) ok
  | [b] =>
    rcases one_exec b with h | h | h <;> rw [h] at ok <;> simp [finish] at ok
    subst x; decide
  | [a,b] =>
    by_cases h0 : a = 0
    · subst a; change some [b] = some x at ok; cases ok; exact Nat.le_refl 1
    by_cases h1 : a = 1
    · subst a; change some [b] = some x at ok; cases ok; exact Nat.le_refl 1
    by_cases h2 : a = 2
    · subst a; change none = some x at ok; contradiction
    apply short _ _ ok
    rw [exec_op a [b] h0 h1 h2]
    rcases one_exec b with h | h | h <;> rw [h]
    · exact Or.inl rfl
    · change finish (step a ([], [])) = none ∨ finish (step a ([], [])) = some []
      unfold step
      dsimp only
      split <;> decide
    · change finish (step a ([], [[]])) = none ∨ finish (step a ([], [[]])) = some []
      unfold step
      dsimp only
      split <;> decide
  | _ :: _ :: _ :: _ => simp at small

theorem run_optimal (n b : UInt8) (h : 2 ≤ n.toNat) :
    Shortest decode (List.replicate n.toNat b) [2,n,b] := by
  constructor
  · change some (List.replicate n.toNat b ++ []) = _
    rw [List.append_nil]
  · intro q ok
    change 3 ≤ q.length
    apply Nat.le_of_not_lt
    intro small
    have bound := tiny q _ (by omega) ok
    rw [List.length_replicate] at bound
    omega


-- Quote an arbitrary byte vector above a live stack.
def load : Bytes → Bytes → Bytes
  | [], p => p
  | b :: bs, p => 1 :: b :: load bs p

theorem load_exec (bs p x : Bytes) (st : List Bytes) (h : exec p = some (x, st)) :
    exec (load bs p) = some (bs ++ x, st) := by
  induction bs with
  | nil => exact h
  | cons b bs ih => rw [load, byte_exec, ih]; rfl

def ansProgram (xs : List (UInt8 × Bool)) : Bytes :=
  19 :: load (toLE (rank xs)) (18 :: literal (xs.map Prod.fst))

theorem ans_roundtrip (xs : List (UInt8 × Bool)) :
    decode (ansProgram xs) = some (xs.map (fun p => if p.2 then 1 else 0)) := by
  have seed : exec (18 :: literal (xs.map Prod.fst)) = some ([], [xs.map Prod.fst]) := rfl
  unfold decode ansProgram
  rw [exec_op 19 _ (by decide) (by decide) (by decide), load_exec _ _ _ _ seed, List.append_nil]
  change finish ((unrank (xs.map Prod.fst) (fromLE (toLE (rank xs)))).map
    (fun bits => (bits, []))) = _
  rw [fromLE_toLE, unrank_rank]
  rfl

-- A local optimizer. The optimality theorem is independent of these rules.
def simplify : Bytes → Bytes
  | 7 :: 7 :: p => p
  | 8 :: 9 :: p => p
  | 9 :: 8 :: p => p
  | p => p

theorem simplify_spec (p : Bytes) :
    Equiv p (simplify p) ∧ (simplify p).length ≤ p.length := by
  unfold simplify
  split
  · exact ⟨cancel_reverse _, by simp; omega⟩
  · exact ⟨cancel_scan _, by simp; omega⟩
  · exact ⟨cancel_delta _, by simp; omega⟩
  · exact ⟨rfl, Nat.le_refl _⟩

-- Avoid generating any search space on the certified run family.
def solve (x : Bytes) : Bytes :=
  let b := x.headD 0
  let n := UInt8.ofNat x.length
  if 2 ≤ n.toNat ∧ x = List.replicate n.toNat b then [2, n, b] else encode x

theorem solve_optimal (x : Bytes) : Shortest decode x (solve x) := by
  unfold solve
  dsimp only
  split
  · next h =>
    have result := run_optimal _ (x.headD 0) h.1
    rw [← h.2] at result
    exact result
  · exact optimal x

-- Conformance cases for composition, operand order, saved values and rejection.
example : decode [4,3,0,65,66] = some [65,66,65,66] := by decide
example : decode [5,3,0,255,128] = some [254,0] := by decide
example : decode [6,3,0,42,17] = some [0,0] := by decide
example : decode [7,8,0,255,1,3] = some [2,2,255] := by decide
example : decode [9,2,4,1] = some [1,2,3,4] := by decide
example : decode [10,0,7,8,9] = some [8,9,7] := by decide
example : decode [11,0,1,2,3] = some [1,3,2] := by decide
example : decode [12,3,0,17] = some [33] := by decide
example : decode [13,1,0,18,1,8,18,0,9] = some [9] := by decide
example : decode [14,1,1,1,0,18,0,55,66] = some [66,55] := by decide
example : decode [15,0,1,2,3] = some [1,3,0] := by decide
example : decode [17,16,1,1,18,0,0] = some [255] := by decide
example : decode [19,1,128,18,0,127] = some [1] := by decide
example : decode [1] = none := by decide
example : decode [2,42] = none := by decide
example : decode [3] = none := by decide
example : decode [4] = none := by decide
example : decode [5,1,42,18,0,1,2] = none := by decide
example : decode [14,1,2,18,0,1] = none := by decide
example : decode [19,1,1,18] = none := by decide
example : decode [255] = none := by decide

-- HutterHunting primitives/v1/synthesis.py at d5df2082.
private def sampleA : Bytes := [0, 255, 1, 127, 128, 13, 42, 42, 200, 5, 0, 253]
private def sampleB : Bytes := [255, 1, 2, 3, 254, 42, 13, 200, 43, 0, 0, 3]
-- bytes((v*v+v)&255 for v in A)
example : decode ([5, 12, 3, 3] ++ literal sampleA) =
    some [0, 0, 2, 128, 128, 182, 14, 14, 8, 30, 0, 6] := by decide
-- bytes(v*3&255 for v in A)
example : decode ([5, 5, 3, 3] ++ literal sampleA) =
    some [0, 253, 3, 125, 128, 39, 126, 126, 88, 15, 0, 247] := by decide
-- A[::-1]
example : decode ([7] ++ literal sampleA) =
    some [253, 0, 5, 200, 42, 42, 13, 128, 127, 1, 255, 0] := by decide
-- A[1:]+A[:1]
example : decode ([10] ++ literal sampleA) =
    some [255, 1, 127, 128, 13, 42, 42, 200, 5, 0, 253, 0] := by decide
-- bytes((v-u)&255 for v,u in zip(A,b"\0"+A))
example : decode ([8] ++ literal sampleA) =
    some [0, 255, 2, 126, 1, 141, 29, 0, 158, 61, 251, 253] := by decide
-- bytes((v-2*u+w)&255 for v,u,w in zip(A,b"\0"+A,b"\0\0"+A))
example : decode ([8, 8] ++ literal sampleA) =
    some [0, 255, 3, 124, 131, 140, 144, 227, 158, 159, 190, 2] := by decide
-- bytes(v^(v>>1) for v in A)
example : decode ([11] ++ literal sampleA) =
    some [0, 128, 1, 64, 192, 11, 63, 63, 172, 7, 0, 131] := by decide
-- bytes(v&255 for v in __import__("itertools").accumulate(A))
example : decode ([9] ++ literal sampleA) =
    some [0, 255, 0, 127, 255, 12, 54, 96, 40, 45, 45, 42] := by decide
-- bytes(__import__("itertools").accumulate(A,int.__xor__))
example : decode ([15] ++ literal sampleA) =
    some [0, 255, 254, 129, 1, 12, 38, 12, 196, 193, 193, 60] := by decide
-- bytes((u+v)&255 for u,v in zip(A,B))
example : decode (5 :: load sampleA (18 :: literal sampleB)) =
    some [255, 0, 3, 130, 126, 55, 55, 242, 243, 5, 0, 0] := by decide
-- bytes(u^v for u,v in zip(A,B))
example : decode (6 :: load sampleA (18 :: literal sampleB)) =
    some [255, 254, 3, 124, 126, 39, 39, 226, 227, 5, 0, 254] := by decide

#print axioms solve_optimal
#print axioms simplify_spec
#print axioms replace_inside
#print axioms ans_roundtrip
#print axioms extension

end MinArc.V1
