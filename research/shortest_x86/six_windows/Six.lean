import Joint
namespace Six
open Joint
structure Plan where
  base : Choice
  extra : Fin 4

def index6 (x : Plan) : Fin 4096 :=
  ⟨(index x.base).val + 1024*x.extra.val,by omega⟩
def decode6 (k : Fin 4096) : Plan :=
  ⟨decode ⟨k.val%1024,by omega⟩,⟨k.val/1024,by omega⟩⟩
theorem complete6 (k : Fin 4096) : index6 (decode6 k) = k := by
  apply Fin.ext
  simp only [index6,decode6,complete]
  omega
theorem roundTrip6 (x : Plan) : decode6 (index6 x) = x := by
  obtain ⟨b,e⟩ := x
  have h : ((index b).val+1024*e.val)%1024 = (index b).val := by omega
  have g : ((index b).val+1024*e.val)/1024 = e.val := by omega
  simp only [decode6,index6,h,g]
  change Plan.mk (decode (index b)) e = _
  rw [roundTrip]

def spans (x : Plan) := lengths x.base ++ [#[1,4,98304,458752][x.extra.val]!]
theorem header6 (x : Plan) (n : Nat) (fits : n < 2^20) :
    let w := (index6 x).val * 2^20 + n
    w < 2^32 ∧ w % 2^20 = n ∧ w / 2^20 = (index6 x).val := by
  have := (index6 x).isLt
  dsimp
  omega

-- Refinement pays strictly exactly when the two cells disagree strictly.
theorem splitGain (a b c d : Nat) :
    min a b + min c d ≤ min (a+c) (b+d) ∧
    (min a b + min c d < min (a+c) (b+d) ↔
      (a < b ∧ d < c) ∨ (b < a ∧ c < d)) := by omega

-- A cell may represent a single event or a complete 24-vote signature.
-- In the latter case a subset table is a function on full signatures.
def charge (pick : Nat → Bool) (x : Cell) := if pick x.key then x.b else x.a
def bill (xs : List Cell) (pick : Nat → Bool) := (xs.map (charge pick)).sum
theorem regroup (pick : Nat → Bool) (k a b c d : Nat) :
    charge pick ⟨k,a+c,b+d⟩ = charge pick ⟨k,a,b⟩ + charge pick ⟨k,c,d⟩ := by
  simp only [charge]
  split <;> rfl

def Stream (xs : List Cell) (pick : Nat → Bool) (n : Nat) :=
  ∃ w paid, QuantEnvelope.Transcript (2^24) w (bill xs pick) paid ∧
    2^30 ≤ w ∧ paid+2 ≤ n*8

theorem floorBound (xs : List Cell) (pick : Nat → Bool) (n : Nat)
    (h : Stream xs pick n) : oracle xs ≤ n*unitB := by
  obtain ⟨w,paid,tr,b,p⟩ := h
  have loss := QuantEnvelope.transcriptBound _ _ _ _ n tr b p
  rw [Nat.mul_assoc] at loss
  apply Nat.le_trans _ loss
  clear loss tr
  induction xs with
  | nil => simp [oracle,bill]
  | cons x xs ih =>
    simp only [oracle,bill,List.map_cons,List.sum_cons] at *
    apply Nat.add_le_add _ ih
    unfold charge
    split <;> omega

abbrev Grid := List (List Nat)
def entry (v : Grid) (i : Fin 4096) :=
  ((v[i.val/64]?.getD [])[i.val%64]?).getD 0

-- Fail closed on missing rows or columns. Traverse each list just once.
def covered (v : Grid) (cut : Nat) : Bool :=
  v.length == 64 && v.all fun row =>
    row.length == 64 && row.all fun q => decide (cut < q)

theorem coverage (v : Grid) (cut : Nat) (ok : covered v cut = true)
    (i : Fin 4096) : cut < entry v i := by
  simp only [covered,Bool.and_eq_true,beq_iff_eq,List.all_eq_true,decide_eq_true_eq] at ok
  have h : i.val/64 < v.length := by rw [ok.1]; omega
  have row := ok.2 _ (List.getElem_mem h)
  have k : i.val%64 < v[i.val/64].length := by rw [row.1]; omega
  unfold entry
  rw [List.getElem?_eq_getElem h,Option.getD_some,List.getElem?_eq_getElem k,Option.getD_some]
  exact row.2 _ (List.getElem_mem k)

abbrev Policy := Fin (2^64)
def Valid (v : Grid) (x : Plan) (m : Policy) (n : Nat) :=
  ∃ xs, entry v (index6 x) = oracle xs ∧ xs.map Cell.key = List.range 64 ∧
    Stream xs m.val.testBit n
def size (packed n : Nat) := fixed + packed + 4 + 8 + n
def Feasible6 (v : Grid) (packed bytes : Nat) :=
  ∃ x m n, Valid v x m n ∧ bytes = size packed n

theorem minimum6 (v : Grid) (packed target : Nat)
    (cuts : ∀ i : Fin 4096, (target-1)*unitB < entry v i)
    (x : Plan) (m : Policy) (h : Valid v x m target) :
    Feasible6 v packed (size packed target) ∧
    ∀ b, Feasible6 v packed b → size packed target ≤ b := by
  refine ⟨⟨x,m,target,h,rfl⟩,?_⟩
  intro b hb
  obtain ⟨y,t,n,⟨xs,eq,_,tr⟩,rfl⟩ := hb
  have cut : (target-1)*unitB < entry v (index6 y) := cuts _
  rw [eq] at cut
  have bound := floorBound _ _ _ tr
  unfold unitB at cut bound
  unfold size
  omega
end Six

namespace Six
open Joint

-- Each of the two disjoint half-tables gives one charge pair for
-- each of the 32 common histories. Tying forces the same action.
def tiedBill (xs : List (Cell × Cell)) :=
  (xs.map fun (x,y) => min (x.a+y.a) (x.b+y.b)).sum

theorem refinement (xs : List (Cell × Cell)) :
    oracle (xs.map Prod.fst) + oracle (xs.map Prod.snd) ≤ tiedBill xs := by
  induction xs with
  | nil => simp [oracle,tiedBill]
  | cons z xs ih =>
    obtain ⟨x,y⟩ := z
    have h := (splitGain x.a x.b y.a y.b).1
    simp only [oracle,tiedBill,List.map_cons,List.sum_cons] at *
    omega

-- Dense raw tables cost one bit for each of 2^k histories.
theorem tableFloor (k : Nat) (h : 14 ≤ k) : 2048 ≤ 2^(k-3) :=
  Nat.pow_le_pow_right (by decide : 0 < 2) (show 11 ≤ k-3 by omega)
end Six
