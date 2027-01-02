import Std
namespace MinArc.Joint

-- Partition the coded events by file, spread band and prior error history.
def bucket (file band previous : Nat) := (file * 4 + band) * 4 + previous
theorem partition (f b p : Nat) (hf : f < 12) (hb : b < 4) (hp : p < 4) :
    bucket f b p < 192 ∧ bucket f b p / 16 = f ∧
    bucket f b p / 4 % 4 = b ∧ bucket f b p % 4 = p := by
  unfold bucket
  omega

-- Positive past net gain is required before the alternative can fire.
def gated (gain : Int) (base proposal : Nat) := if gain > 0 then proposal else base
theorem reject (gain : Int) (base proposal : Nat) (h : gain ≤ 0) :
    gated gain base proposal = base := if_neg (by omega)

-- The gate maximizes its discounted score with fallback score zero.
-- This local criterion need not minimize future arithmetic length.
theorem fallback (scores : List Int) :
    0 ≤ scores.foldl max 0 := by
  suffices ∀ s : Int, 0 ≤ s → 0 ≤ scores.foldl max s from this 0 (by decide)
  induction scores with
  | nil => intro s hs; exact hs
  | cons a xs ih =>
    intro s hs
    exact ih (max s a) (by omega)

-- Unique value on removal equals the gap to the next smallest charge.
def removed (best next : Nat) := next - best
theorem diversity (best next : Nat) (h : best ≤ next) :
    best + removed best next = next ∧
    (removed best next = 0 ↔ best = next) := by
  unfold removed
  omega

-- Nonadjacent context taps and bounded history/phase tables.
theorem keys (near far cell phase byte : Nat)
    (hn : near < 64) (hf : far < 64) (hc : cell < 16)
    (hp : phase < 16) (hb : byte < 256) :
    (near*64+far)*16+cell < 65536 ∧
    (phase*256+byte)*16+cell < 65536 := by omega

-- Each additional proposal either extends attainable support or ties it.
theorem addContext (old proposal : Nat) :
    min old proposal + (old - proposal) = old := by omega

-- One byte selects among 32 gated subsets and five individual controls.
-- Actual packed-reader bytes remain an explicit independent variable.
def total (main reader : Nat) := main + 1 + 61369 + reader
theorem breakEven (main reader : Nat) :
    total main reader < 569139 ↔ main + reader ≤ 507768 := by
  unfold total
  omega

theorem jointMinimum (costs : List Nat) (winner : Nat)
    (checked : costs.all (fun n => decide (winner ≤ n)) = true)
    (present : winner ∈ costs) (reader : Nat) :
    total winner reader ∈ costs.map (fun m => total m reader) ∧
    ∀ m ∈ costs, total winner reader ≤ total m reader := by
  constructor
  · exact List.mem_map.mpr ⟨winner, present, rfl⟩
  · intro m hm
    have h := of_decide_eq_true (List.all_eq_true.mp checked m hm)
    unfold total
    omega

end MinArc.Joint
