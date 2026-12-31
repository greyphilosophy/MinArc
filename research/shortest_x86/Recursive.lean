import Std

namespace Recursive

-- SSE2 increments the signed high half when bit 15 of the product
-- is set. This includes negative products and the exact halfway case.
theorem roundedUpdate (z : Int) :
    (z / 32768 + 1) / 2 = z / 65536 + (if z % 65536 ≥ 32768 then 1 else 0) := by
  split <;> omega

-- 1. Error-gated calibration. Counts are halved before overflow.
structure Counts where
  ones : Nat
  n : Nat
  valid : ones ≤ n
  capped : n ≤ 4096

def update (c : Counts) (bit : Bool) : Counts :=
  let d := if c.n = 4096 then 2 else 1
  ⟨c.ones/d + bit.toNat, c.n/d + 1, by
    have := c.valid
    cases bit <;> simp [d,Bool.toNat] <;> split <;> omega, by
    have := c.capped
    simp [d]
    split <;> omega⟩

def rate (c : Counts) := (4096*c.ones+2048)/(c.n+1)

theorem interior (c : Counts) : rate c < 4096 := by
  unfold rate
  apply (Nat.div_lt_iff_lt_mul (by omega)).2
  have := c.valid
  omega

abbrev Prob := Fin 4096
def correct (p : Prob) (c : Counts) (k : Nat) (hk : 0 < k) : Prob :=
  ⟨(p.val*(k-1)+rate c)/k, by
    apply (Nat.div_lt_iff_lt_mul hk).2
    have h := Nat.mul_le_mul_right (k-1) (Nat.le_of_lt p.isLt)
    have := interior c
    omega⟩

def fail (history : Fin 8) (p : Prob) (bit : Bool) : Fin 8 :=
  let err := if bit then 4095 - p.val else p.val
  ⟨(2*history.val + (decide (1819 < err)).toNat) % 8, Nat.mod_lt _ (by decide)⟩

def calibrate (p : Prob) (c : Counts) (h : Fin 8) : Prob :=
  if c.n < 32 then p else correct p c (if h.val = 0 then 32 else 16) (by split <;> decide)

-- 2. A correction can index its table by the output of the previous layer.
def refine (lookup : Nat → Prob → Counts) : Nat → Prob → Prob
  | 0, p => p
  | n+1, p =>
    let c := lookup n p
    refine lookup n (if c.n < 64 then p else correct p c 32 (by decide))

theorem causal (a b : Nat → Prob → Counts) (n : Nat)
    (h : ∀ i, i < n → ∀ p, a i p = b i p) (p : Prob) :
    refine a n p = refine b n p := by
  induction n generalizing p with
  | zero => rfl
  | succ n ih =>
    simp only [refine,h n (by omega)]
    exact ih (fun i hi => h i (by omega)) _

-- 3. Zero is the root and the absent-edge sentinel. New nodes get
-- consecutive positive ids. An existing edge never changes.
def allocate (edge next visits : Nat) : Nat × Nat :=
  if edge = 0 ∧ next < 32768 ∧ 16 ≤ visits then (next,next+1) else (edge,next)

theorem fresh (e n v : Nat) (he : e < n) (hn : n ≤ 32768) :
    (allocate e n v).1 < (allocate e n v).2 ∧
    (allocate e n v).2 ≤ 32768 ∧
    ((allocate e n v).1 = e ∨ (allocate e n v).1 = n) ∧
    (e ≠ 0 → allocate e n v = (e,n)) := by
  unfold allocate
  split <;> simp_all <;> omega

def predict (a b d : Bool) (h : Fin 8) (first leaf : Counts)
    (lookup : Nat → Prob → Counts) (p : Prob) : Prob :=
  let q := if a then calibrate p first h else p
  let r := if b then refine lookup 2 q else q
  if d && leaf.n ≥ 16 then correct r leaf 64 (by decide) else r

theorem reference (h : Fin 8) (c t : Counts) (l : Nat → Prob → Counts) (p : Prob) :
    predict false false false h c t l p = p := rfl

-- 4. A wrapper expands the program prefix and leaves the packet untouched.
-- An edge is admitted only after its complete inner ELF compares equal.
abbrev Bytes := List UInt8
structure Layer where
  packed : Bytes
  expand : Bytes → Bytes

def load (l : Layer) (packet : Bytes) := l.expand l.packed ++ packet

theorem chain (outer inner : Layer) (code packet : Bytes)
    (a : outer.expand outer.packed = inner.packed)
    (b : inner.expand inner.packed = code) :
    load outer packet = inner.packed ++ packet ∧ load inner packet = code ++ packet := by
  simp [load,a,b]

-- Unsigned byte renormalization uses an inclusive range. At the start
-- of a decision distinct top bytes guarantee at least two possible codes.
theorem splitValid (lo hi p : Nat) (h : lo < hi) (hp : p < 4096) :
    lo ≤ lo + (hi-lo)*p/4096 ∧ lo + (hi-lo)*p/4096 < hi := by
  have hh := Nat.mul_lt_mul_of_pos_left hp (show 0 < hi-lo by omega)
  have hd : (hi-lo)*p/4096 < hi-lo := (Nat.div_lt_iff_lt_mul (by decide)).2 hh
  omega

-- 5. Eight switch combinations and the old winning control. Each level
-- independently chooses byte context depth 2, 3, 4 or 5.
inductive Stack where
  | raw
  | once (a : Fin 4)
  | twice (a b : Fin 4)

def column : Stack → Nat
  | .raw => 0
  | .once a => 1+a.val
  | .twice a b => 5+4*a.val+b.val

structure Program where
  family : Fin 9
  stack : Stack

def index (p : Program) := 21*p.family.val + column p.stack

theorem bounded (p : Program) : index p < 189 := by
  unfold index
  cases p.stack <;> simp [column] <;> omega

theorem covers (i : Nat) (h : i < 189) : ∃ p, index p = i := by
  have hs : ∃ s, column s = i%21 := by
    by_cases hz : i%21=0
    · exact ⟨.raw,hz.symm⟩
    by_cases h1 : i%21<5
    · exact ⟨.once ⟨i%21-1,by omega⟩,by simp [column]; omega⟩
    exact ⟨.twice ⟨(i%21-5)/4,by omega⟩ ⟨(i%21-5)%4,by omega⟩,by simp [column]; omega⟩
  obtain ⟨s,hs⟩ := hs
  exact ⟨⟨⟨i/21,by omega⟩,s⟩,by simp [index,hs];omega⟩

structure Row where
  id : Nat
  main : Nat
  prefixBytes : Nat
  loader : Nat
  measured : Nat

def price (r : Row) := r.main + 5702 + r.prefixBytes + r.loader

def certify (rows : List Row) (i n old : Nat) :=
  decide (n ≤ old) && (rows.map Row.id == List.range 189) &&
  rows.all (fun r => decide (r.measured = price r ∧ n ≤ price r ∧
    (price r = n ↔ r.id = i))) && decide (i < 189)

def realizes (rows : List Row) (p : Program) (n : Nat) :=
  ∃ r ∈ rows, r.id = index p ∧ r.measured = n

theorem minimum (rows : List Row) (i n old : Nat) (ok : certify rows i n old = true) :
    n ≤ old ∧ (∃ p, realizes rows p n) ∧
    (∀ p, ∃ cost, realizes rows p cost) ∧
    (∀ p cost, realizes rows p cost → n ≤ cost ∧ (cost = n → index p = i)) := by
  simp only [certify,Bool.and_eq_true,beq_iff_eq,List.all_eq_true,decide_eq_true_eq] at ok
  obtain ⟨⟨⟨prior,ids⟩,bounds⟩,hi⟩ := ok
  have present (p : Program) : ∃ r ∈ rows, r.id = index p := by
    have m := List.mem_range.mpr (bounded p)
    rw [← ids] at m
    exact List.mem_map.mp m
  obtain ⟨w,hw⟩ := covers i hi
  obtain ⟨r,hr,ek⟩ := present w
  have br := bounds r hr
  refine ⟨prior,⟨w,r,hr,ek,br.1.trans (br.2.2.mpr (ek.trans hw))⟩,?_,?_⟩
  · intro p
    obtain ⟨a,ha,hk⟩ := present p
    exact ⟨_,a,ha,hk,rfl⟩
  · rintro p cost ⟨a,ha,hk,rfl⟩
    obtain ⟨eq,hb,hit⟩ := bounds a ha
    rw [eq,← hk]
    exact ⟨hb,hit.mp⟩
end Recursive
