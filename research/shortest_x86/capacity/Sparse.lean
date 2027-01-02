import Std

namespace MinArc.Sparse

-- The C++ history register and multiplicative hash use unsigned 32-bit wrap.
def key (b h : Nat) :=
  if b ≤ 8 then ((h % 256) * 2654435761) % 4294967296 else h % 65536

def bank (b h : Nat) := key b h % b

def available (k b : Nat) := k + 8 * (b-1)

def slot (k b h j : Nat) :=
  if j < k-8 then j else j + 8 * bank b h

theorem causal (k b h h' j : Nat) (same : key b h = key b h') :
    slot k b h j = slot k b h' j := by simp [slot,bank,same]

theorem inRange (k b h j : Nat) (hb : 0 < b) (hj : j < k) :
    slot k b h j < available k b := by
  have lt : bank b h < b := Nat.mod_lt _ hb
  unfold slot available
  split <;> omega

theorem distinct (k b h i j : Nat) (eq : slot k b h i = slot k b h j) : i = j := by
  unfold slot at eq
  split at eq <;> split at eq <;> omega

theorem dense (k h j : Nat) : slot k 1 h j = j := by have h0 : bank 1 h = 0 := Nat.mod_one _; simp [slot,h0]

theorem shared (k b h j : Nat) (hj : j < k-8) : slot k b h j = j := by
  simp [slot,hj]

-- Distinct routes have disjoint private slots.
theorem disjoint (k b h g i j : Nat) (d : bank b h ≠ bank b g)
    (hi : k-8 ≤ i) (hi' : i < k) (hj : k-8 ≤ j) (hj' : j < k) :
    slot k b h i ≠ slot k b g j := by
  simp only [slot,if_neg (Nat.not_lt.mpr hi),if_neg (Nat.not_lt.mpr hj)]
  omega

def selected (k b h : Nat) := (List.range k).map (slot k b h)

theorem activeCount (k b h : Nat) :
    (selected k b h).length = k ∧ (selected k b h).Nodup := by
  refine ⟨by simp [selected], ?_⟩
  unfold selected List.Nodup
  apply List.Pairwise.map (R := fun a b : Nat => a ≠ b)
  · intro i j hne eq
    exact hne (distinct k b h i j eq)
  · exact List.nodup_range

-- Each cell holds all persistent per-expert tensors. Only selected
-- cells may change, including when a bank is revisited after a gap.
def step {α : Type} (k b h : Nat) (old next : Nat → α) (i : Nat) :=
  if i ∈ selected k b h then next i else old i

theorem retained {α : Type} (k b h i : Nat) (old next : Nat → α)
    (off : i ∉ selected k b h) : step k b h old next i = old i := by
  simp [step,off]

def tensorBytes (k b w : Nat) := available k b * ((32768+256+1)*w*4)

theorem bankCost (k b w : Nat) (pos : b > 0) :
    tensorBytes k (b+1) w = tensorBytes k b w + 8*((32768+256+1)*w*4) := by
  have e : available k (b+1) = available k b + 8 := by unfold available; omega
  simp only [tensorBytes,e,Nat.add_mul]

def grid := [16,32,48,64].flatMap fun k =>
  [1,2,4,8].map fun b => [available k b,k,b,30]

theorem reachable : [1,2,4,8].all (fun b =>
    (List.range b).all (fun i => bank b i == i)) = true := by decide

theorem coverage : grid.Nodup ∧ grid.length = 16 := by decide

def spark : List (Nat × Nat) := [(32,61),(64,57),(128,49),(256,33),(512,1)]

theorem sparkCapacity : spark.all (fun (k,b) =>
    available k b == 512 && tensorBytes k b 512 == 34629222400 &&
    (List.range b).all (fun i => bank b i == i)) = true := by decide

-- Conditions on future prices, independent of any fitted learning curve.
theorem forecast (stream reader low high overhead target : Nat)
    (lo : low ≤ stream) (hi : stream ≤ high) (cost : reader = overhead) :
    (high + overhead < target → stream + reader < target) ∧
    (target ≤ low + overhead → target ≤ stream + reader) := by omega

theorem breakEven (s r s' r' : Nat) :
    s' + r' < s + r ↔ (r' : Int) - r < (s : Int) - s' := by omega

end MinArc.Sparse
