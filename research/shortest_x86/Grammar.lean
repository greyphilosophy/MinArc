import Std

namespace Grammar

-- An edit toggles a source option. No edits run at decompression time.
-- In order, the choices are token swap, earlier snapshot, sparse model,
-- and picture contexts. Mix indices select May, quarter, half, April, text.
abbrev Edit := Fin 4
abbrev Mask := BitVec 4
def flag (e : Edit) : Mask := 1 <<< e.val
def step (x : Mask) (e : Edit) := x ^^^ flag e
def normalize (es : List Edit) : Mask := es.foldl step 0

structure Program where
  edits : List Edit
  bound : edits.length ≤ 8
  mix : Fin 5
  plain : Bool
  tail : Bool

-- 1. Every normal form has a word in the bounded syntax.
def spell (x : Mask) : List Edit :=
  ([0,1,2,3] : List Edit).filter fun e => x.getLsbD e.val

theorem spelling : ∀ x : Mask, (spell x).length ≤ 8 ∧ normalize (spell x) = x := by
  decide

def index (x : Mask) (mix : Fin 5) (plain : Bool) :=
  10*x.toNat + 2*mix.val + plain.toNat

def key (p : Program) := index (normalize p.edits) p.mix p.plain

-- Distinct normalized settings never share a ledger index.
theorem index_unique {a b : Mask} {m n : Fin 5} {u v : Bool}
    (h : index a m u = index b n v) : a = b ∧ m = n ∧ u = v := by
  unfold index at h
  have left : (10*a.toNat + 2*m.val + u.toNat) / 10 = a.toNat := by cases u <;> simp [Bool.toNat] <;> omega
  have right : (10*b.toNat + 2*n.val + v.toNat) / 10 = b.toNat := by cases v <;> simp [Bool.toNat] <;> omega
  rw [h,right] at left
  have ab : a = b := BitVec.eq_of_toNat_eq left.symm
  subst b
  clear left right
  cases u <;> cases v <;> simp [Bool.toNat] at h ⊢ <;> omega

theorem inRange (p : Program) : key p < 160 := by
  have h := (normalize p.edits).isLt
  unfold key index
  have b : p.plain.toNat ≤ 1 := by cases p.plain <;> decide
  omega

theorem exhaustive (n : Nat) (h : n < 160) (t : Bool) :
    ∃ p : Program, key p = n ∧ p.tail = t := by
  let x := BitVec.ofNat 4 (n/10)
  have hx : x.toNat = n/10 := by
    simp [x, BitVec.toNat_ofNat]
    omega
  refine ⟨⟨spell x,(spelling x).1,⟨n%10/2,by omega⟩,decide (n%2=1),t⟩,?_,rfl⟩
  simp only [key,index,(spelling x).2,hx]
  by_cases h2 : n%2=1 <;> simp [h2] <;> omega

-- 2. Reordering or cancelling toggles preserves the state even inside a word.
theorem commute (a b : Edit) (l r : List Edit) :
    normalize (l ++ a::b::r) = normalize (l ++ b::a::r) := by
  have eq (x : Mask) : step (step x a) b = step (step x b) a := by
    unfold step
    generalize flag a = i
    generalize flag b = j
    bv_decide
  simp only [normalize,List.foldl_append,List.foldl_cons,eq]

theorem cancel (a : Edit) (l r : List Edit) :
    normalize (l ++ a::a::r) = normalize (l ++ r) := by
  have eq (x : Mask) : step (step x a) a = x := by
    unfold step
    generalize flag a = i
    bv_decide
  simp only [normalize,List.foldl_append,List.foldl_cons,eq]

def canonical (p : Program) : Program :=
  ⟨spell (normalize p.edits),(spelling _).1,p.mix,p.plain,p.tail⟩

theorem sameImage {α : Type} (emit : Nat → Bool → α) (p : Program) :
    emit (key (canonical p)) (canonical p).tail = emit (key p) p.tail := by
  simp [canonical,key,(spelling _).2]

-- 3. The fixed linker script has a prefix, a mandatory initialized data
-- segment, and the main and side streams. BSS and the virtual gap cost no
-- file bytes. The section sizes are the empirical inputs to this model.
structure Row where
  id : Nat
  front : Nat
  data : Nat
  main : Nat
  cut : Bool

def align (x : Nat) := (x+31)/32*32
def payload (r : Row) := r.main+5702
def floorBytes (r : Row) := r.front + r.data + payload r

def price (r : Row) (tail : Bool) :=
  if tail then align r.front + r.data + payload r
  else align (r.front + payload r) + r.data

theorem bounds (r : Row) (t : Bool) :
    floorBytes r ≤ price r t ∧ price r t ≤ floorBytes r + 31 := by
  unfold price floorBytes align
  split <;> omega

-- 4. A strict cutoff preserves ties. No estimate of relative compression
-- or execution speed is used as a bound.
theorem prune (r : Row) (incumbent : Nat) (h : incumbent < floorBytes r) (t : Bool) :
    incumbent < price r t := Nat.lt_of_lt_of_le h (bounds r t).1

def check (win : Nat) (r : Row) :=
  if r.cut then decide (win < floorBytes r)
  else decide (win ≤ price r false ∧ win ≤ price r true)

theorem lower (r : Row) (n : Nat) (ok : check n r = true) (t : Bool) :
    n ≤ price r t := by
  unfold check at ok
  split at ok
  · exact Nat.le_of_lt (prune r n (of_decide_eq_true ok) t)
  · have h := of_decide_eq_true ok
    cases t
    · exact h.1
    · exact h.2

-- 5. A concrete index and layout must attain the price. Completeness and
-- bounds are checked independently of the optimizer's traversal order.
def certified (rows : List Row) (id : Nat) (tail : Bool) (n : Nat) :=
  (rows.map Row.id == List.range 160) && rows.all (check n) &&
  rows.any (fun r => r.id == id && price r tail == n)

def realizes (rows : List Row) (p : Program) (n : Nat) :=
  ∃ r ∈ rows, r.id = key p ∧ price r p.tail = n

theorem optimal (rows : List Row) (id : Nat) (tail : Bool) (n : Nat)
    (ok : certified rows id tail n = true) :
    (∃ winner : Program, key winner = id ∧ winner.tail = tail ∧ realizes rows winner n) ∧
    (∀ p : Program, ∃ cost, realizes rows p cost) ∧
    (∀ p : Program, ∀ cost, realizes rows p cost → n ≤ cost) := by
  simp only [certified,Bool.and_eq_true,beq_iff_eq,List.all_eq_true,List.any_eq_true] at ok
  obtain ⟨⟨cover,checks⟩,r,mem,eq,hit⟩ := ok
  have occurs := List.mem_map_of_mem (f:=Row.id) mem
  rw [cover,eq] at occurs
  obtain ⟨w,kw,tw⟩ := exhaustive id (List.mem_range.mp occurs) tail
  refine ⟨⟨w,kw,tw,r,mem,eq.trans kw.symm,by rw [tw,hit]⟩,?_,?_⟩
  · intro p
    have h := List.mem_range.mpr (inRange p)
    rw [← cover] at h
    obtain ⟨a,ha,hk⟩ := List.mem_map.mp h
    exact ⟨_,a,ha,hk,rfl⟩
  · rintro p cost ⟨a,ha,_,rfl⟩
    exact lower a n (checks a ha) p.tail

-- The witness is tested externally. Even if some other templates fail
-- reconstruction, removing them cannot introduce a cheaper program.
theorem exactMinimum (rows : List Row) (id : Nat) (tail : Bool) (n : Nat)
    (ok : certified rows id tail n = true)
    (exact : Nat → Bool → Prop) (replay : exact id tail) :
    (∃ p, exact (key p) p.tail ∧ realizes rows p n) ∧
    (∀ p, exact (key p) p.tail → ∀ cost, realizes rows p cost → n ≤ cost) := by
  obtain ⟨⟨w,hw,ht,priceW⟩,_,bound⟩ := optimal rows id tail n ok
  exact ⟨⟨w,by rwa [hw,ht],priceW⟩,fun p _ => bound p⟩

-- If the checker reports a unique normalized winner, all programs at
-- the optimal price must compile with that same index and placement.
def isolated (rows : List Row) (id : Nat) (tail : Bool) (n : Nat) :=
  rows.all fun r => [false,true].all fun t =>
    decide (price r t = n → r.id = id ∧ t = tail)

theorem onlyWinner (rows : List Row) (id : Nat) (tail : Bool) (n : Nat)
    (ok : isolated rows id tail n = true) (p : Program) (h : realizes rows p n) :
    key p = id ∧ p.tail = tail := by
  obtain ⟨r,mem,eq,hit⟩ := h
  simp only [isolated,List.all_eq_true,decide_eq_true_eq] at ok
  rw [← eq]
  exact ok r mem p.tail (by cases p.tail <;> simp) hit

end Grammar
