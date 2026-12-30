import Std

namespace Composition

-- One step of the sparse sample grid. Dropping a band removes 11520
-- positions. The corresponding physical values have fourfold spacing.
def expand : Nat → Nat → Nat
  | 0, x => x
  | n+1, x => if x < 15360 then x else 4 * expand n (x-11520)

def compact : Nat → Nat → Nat
  | 0, x => x
  | n+1, x => if x < 15360 then x else 11520 + compact n (x/4)

theorem high (n x : Nat) (h : 3840 ≤ x) : 3840 ≤ expand n x := by
  induction n generalizing x with
  | zero => exact h
  | succ n ih =>
    rw [expand]
    split
    · exact h
    · have := ih (x-11520) (by omega)
      omega

theorem sparse (n x : Nat) : compact n (expand n x) = x := by
  induction n generalizing x with
  | zero => rfl
  | succ n ih =>
    rw [expand, compact]
    split
    · simp_all
    · have hx := high n (x-11520) (by omega)
      rw [if_neg (by omega), Nat.mul_div_cancel_left _ (by decide : 0 < 4), ih]
      omega

-- The schedule sets predictor memory and order at each reset. An
-- uninterrupted segment uses the recovered state from its predecessor.
theorem reset {S : Type} (initial old : S) (flag : Bool) (p : S → Int)
    (update : S → Int → S) (sample : Int) :
    let s := if flag then initial else old
    let residual := sample - p s
    update s (p s + residual) = update s sample := by
  dsimp
  congr 1
  omega

-- Causal multiscale windows. Each of the 16 bits precedes the current bit.
theorem spatial (row i k : Nat) (hr : row ∈ [1,2,3,4,8])
    (valid : row*1728-8+16 ≤ i) (hk : k < 16) :
    i-(row*1728-8)-16+k < i ∧ row*1728-8 > 0 := by
  simp at hr
  omega

-- Strict separation from a reserved slot per rank, assuming monotone
-- rounded CDF values. Floating-point CDF evaluation is checked by replay.
theorem slots (cdf : Nat → Nat) (mono : ∀ i, cdf i ≤ cdf (i+1)) (i : Nat) :
    i + cdf i < i+1 + cdf (i+1) := by
  have := mono i
  omega

-- A 16-bit probability selects a nonempty subinterval, independently
-- of the masked histories and adaptive weights used to compute it.
theorem partition (lo hi p : Nat) (h : lo < hi) (hp : p < 65536) :
    lo ≤ lo+(hi-lo)*p/65536 ∧ lo+(hi-lo)*p/65536 < hi := by
  have mul := Nat.mul_lt_mul_of_pos_left hp (show 0 < hi-lo by omega)
  have : (hi-lo)*p/65536 < hi-lo := (Nat.div_lt_iff_lt_mul (by decide)).2 mul
  omega

theorem placement {α : Type} (code header tail : List α)
    (pack unpack : List α → List α) (ok : unpack (pack (code ++ header)) = code ++ header) :
    unpack (pack (code ++ header)) ++ tail = code ++ (header ++ tail) := by
  rw [ok, List.append_assoc]

theorem delta (prev value : BitVec 32) : prev + (value - prev) = value := by
  bv_decide

def push (x start freq : Nat) := x/freq*268435456 + (start + x%freq)
def pop (x start freq : Nat) := x/268435456*freq + (x%268435456-start)

theorem ans (x start f : Nat) (hf : 0 < f) (hb : start + f ≤ 268435456) :
    let y := push x start f
    start ≤ y%268435456 ∧ y%268435456 < start+f ∧ pop y start f = x := by
  have h := Nat.mod_lt x hf
  have r : push x start f % 268435456 = start + x%f := by unfold push; omega
  have q : push x start f / 268435456 = x/f := by unfold push; omega
  dsimp only [pop]
  rw [r,q]
  have hx := Nat.mod_add_div x f
  rw [Nat.mul_comm (x/f) f]
  omega

theorem refill (x : Nat) : x/256*256 + x%256 = x := by omega

-- Pointwise agreement of a mixed prefix reader. Any deterministic
-- update (including its masked history, counts and weights) stays in
-- lockstep with the writer when the code is in the chosen interval.
theorem mixer {State : Type} (update : State → Bool → State)
    (score : State → Nat) (s : State) (lo hi code : Nat) (bit : Bool)
    (inside : if bit then code ≤ lo + (hi-lo)*score s/65536
              else lo + (hi-lo)*score s/65536 < code) :
    let decoded := decide (code ≤ lo + (hi-lo)*score s/65536)
    decoded = bit ∧ update s decoded = update s bit := by
  have he : decide (code ≤ lo + (hi-lo)*score s/65536) = bit := by
    cases bit <;> simp at inside ⊢ <;> exact inside
  exact ⟨he, congrArg (update s) he⟩

-- The field-major array of 25 records reserves four lanes per word.
def address (word lane record : Nat) := (4*word+lane)*25+record

theorem addressBound (word lane record : Nat)
    (hw : word < 48) (hl : lane < 4) (hr : record < 25) :
    address word lane record < 4800 := by unfold address; omega

theorem addressUnique (w l r a b c : Nat)
    (hl : l < 4) (hr : r < 25) (hb : b < 4) (hc : c < 25)
    (h : address w l r = address a b c) :
    w = a ∧ l = b ∧ r = c := by unfold address at h; omega

-- The unique interval selected by a cumulative model determines the rank.
theorem uniqueCell (f : Nat → Nat) (ordered : ∀ i j, i ≤ j → f i ≤ f j)
    (i j code : Nat) (hi : f i ≤ code ∧ code < f (i+1))
    (hj : f j ≤ code ∧ code < f (j+1)) : i = j := by
  by_cases h : i < j
  · have := ordered (i+1) j h
    omega
  by_cases h' : j < i
  · have := ordered (j+1) i h'
    omega
  omega

structure Program where
  multiscale : Bool
  segmented : Bool
  direct : Bool
  embedded : Bool
  mixed : Bool

def index (p : Program) :=
  16*p.multiscale.toNat + 8*p.segmented.toNat + 4*p.direct.toNat +
  2*p.embedded.toNat + p.mixed.toNat

def atIndex (i : Fin 32) : Program :=
  ⟨decide (i.val ≥ 16), decide (i.val/8%2=1), decide (i.val/4%2=1),
   decide (i.val/2%2=1), decide (i.val%2=1)⟩

theorem coverage : ∀ i : Fin 32, index (atIndex i) = i.val := by decide

theorem bound (p : Program) : index p < 32 := by
  have b (v : Bool) : v.toNat ≤ 1 := by cases v <;> decide
  have := b p.multiscale
  have := b p.segmented
  have := b p.direct
  have := b p.embedded
  have := b p.mixed
  unfold index
  omega

structure Row where
  id : Nat
  main : Nat
  geo : Nat
  pic : Nat
  reader : Nat
  bootstrap : Nat
  file : Nat

def bytes (r : Row) := r.main + 5702 + r.geo + r.pic + r.reader + r.bootstrap
def realizes (rows : List Row) (p : Program) (n : Nat) :=
  ∃ r ∈ rows, r.id = index p ∧ r.file = n

def check (rows : List Row) (i n previous : Nat) :=
  (rows.map Row.id == List.range 32) && decide (n ≤ previous ∧ i < 32) &&
  rows.all (fun r => decide (r.file = bytes r ∧ n ≤ r.file ∧ (r.id = i → r.file = n)))

theorem minimum (rows : List Row) (i n previous : Nat) (ok : check rows i n previous = true) :
    n ≤ previous ∧ (∃ p, realizes rows p n) ∧
    (∀ p, ∃ c, realizes rows p c) ∧ (∀ p c, realizes rows p c → n ≤ c) := by
  simp only [check,Bool.and_eq_true,beq_iff_eq,List.all_eq_true,decide_eq_true_eq] at ok
  obtain ⟨⟨ids,hprev,hi⟩,valid⟩ := ok
  have present (p : Program) : ∃ r ∈ rows, r.id = index p := by
    have m := List.mem_range.mpr (bound p)
    rw [← ids] at m
    exact List.mem_map.mp m
  let w := atIndex ⟨i,hi⟩
  obtain ⟨r,hr,hk⟩ := present w
  refine ⟨hprev,⟨w,r,hr,hk,(valid r hr).2.2 (hk.trans (coverage ⟨i,hi⟩))⟩,?_,?_⟩
  · intro p
    obtain ⟨a,ha,he⟩ := present p
    exact ⟨_,a,ha,he,rfl⟩
  · rintro p c ⟨a,ha,_,rfl⟩
    exact (valid a ha).2.1

end Composition
