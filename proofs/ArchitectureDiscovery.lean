import proofs.Network

/-!
The x86 search contracts only duplicate banks. Temporal groups specify
retention; nominal bank boundaries carry no local state or reductions.
Only the geometry is proved here. Native traces and ELF sizes are inputs.
-/
namespace MinArc.ArchDiscovery

abbrev Shape := Nat × Nat × Nat × Bool
abbrev Key := Nat × Nat × Bool

def widths := [64,128,256]
def banks := [1,2,4]
def shapes : List Shape := widths.flatMap fun w => banks.flatMap fun h =>
  (banks.filter (· ≤ h)).flatMap fun g => [(w,h,g,false), (w,h,g,true)]

def lower (s : Shape) : Key :=
  let (w,_,g,f) := s
  (w,g,f && decide (64 < w))

def search := (shapes.map lower).eraseDups

theorem size : shapes.length = 36 ∧ search.length = 15 := by decide

theorem coverage : shapes.all (fun s => decide (lower s ∈ search)) = true ∧
    search.all (fun k => decide (k ∈ shapes.map lower)) = true := by decide

def geometry (s : Shape) :=
  let (w,h,g,_) := s
  w / h * (h / g) = w / g ∧ 64 ≤ w ∧ 64 * (w / 64) = w ∧
    0 < g ∧ g * (w / g) = w ∧ 0 < w / g

instance (s : Shape) : Decidable (geometry s) := by unfold geometry; dsimp; infer_instance

theorem valid (s : Shape) (hs : s ∈ shapes) : geometry s := by
  have h : shapes.all (fun s => decide (geometry s)) = true := by decide
  exact of_decide_eq_true (List.all_eq_true.mp h s hs)

def rates : Nat → List Nat
  | 1 => [12]
  | 2 => [12,14]
  | _ => [12,14,10,15]

def bankRate (w h g i : Nat) :=
  (rates g)[i / (w / h) / (h / g)]?.getD 0

def rate (w g i : Nat) := (rates g)[i / (w / g)]?.getD 0

def sources (w : Nat) (f : Bool) (i : Nat) :=
  if f then (List.range (w/64)).map (fun j => i+64*j) else [i]

-- A fold over a single slice is the identity, with no floating operations.
theorem equivalent (w h g : Nat) (f : Bool) (hs : (w,h,g,f) ∈ shapes) (i : Nat) :
    bankRate w h g i = rate w g i ∧
    sources w f i = sources w (lower (w,h,g,f)).2.2 i := by
  have hv := valid _ hs
  change w / h * (h / g) = w / g ∧ 64 ≤ w ∧ _ at hv
  constructor
  · unfold bankRate rate
    rw [Nat.div_div_eq_div_mul, hv.1]
  · by_cases hw : 64 < w
    · simp [lower, hw]
    · have : w = 64 := by omega
      subst w; cases f <;> rfl

theorem inRange (w h g i j : Nat) (f : Bool) (hs : (w,h,g,f) ∈ shapes)
    (hi : i < 64) (hj : j ∈ sources w f i) : j < w := by
  have hv := valid _ hs
  change _ ∧ 64 ≤ w ∧ 64 * (w / 64) = w ∧ _ at hv
  cases f with
  | false => simp [sources] at hj; omega
  | true =>
    simp [sources] at hj
    obtain ⟨k,hk,rfl⟩ := hj
    omega

-- Emit integer numerators in the network language. The native reader
-- scales by 1/16 before the state addition; no float rounding lemma needed
-- to identify two identical sequences of numerators and source indices.
open Network Network.Term

def retained (w g i : Nat) := pair .mul (lit (rate w g i)) (slot i)

theorem sameTerm (w h g i : Nat) (f : Bool) (hs : (w,h,g,f) ∈ shapes) :
    pair .mul (lit (bankRate w h g i)) (slot i) = retained w g i := by
  rw [(equivalent w h g f hs i).1]; rfl

-- Order is columns/key 0, columns/87, rows/0, rows/87.
abbrev Charge := Nat × Nat
def total (c : Charge) := c.1 + c.2 + (42267 - 4800) + 4573 + (18253 - 4) + 1080

def ledger (cost : Key → List Charge) :=
  search.flatMap (fun k => (cost k).map total)

theorem minimum (cost : Key → List Charge) (winner : Nat)
    (attained : winner ∈ ledger cost)
    (bound : (ledger cost).all (fun v => decide (winner ≤ v)) = true) :
    winner ∈ ledger cost ∧ ∀ s ∈ shapes, ∀ c ∈ cost (lower s), winner ≤ total c := by
  refine ⟨attained, ?_⟩
  intro s hs c hc
  have seen := of_decide_eq_true (List.all_eq_true.mp coverage.1 s hs)
  exact of_decide_eq_true (List.all_eq_true.mp bound (total c)
    (List.mem_flatMap.mpr ⟨lower s, seen, List.mem_map.mpr ⟨c,hc,rfl⟩⟩))

end MinArc.ArchDiscovery
