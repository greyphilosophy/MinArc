import Std

/-! JX01 extended-group dispatch after the shared plan, size and length
    checks. Modes 0–4 keep their own decoders. A successful result names
    the algorithm by its canonical ID. Codec inverses are hypotheses. -/
namespace JXModes

def raster (n w : Nat) : Prop := 8 ≤ w ∧ w ≤ 1024 ∧ 0 < n ∧ n % w = 0
instance (n w : Nat) : Decidable (raster n w) := by unfold raster; infer_instance

def ordinary (m : Nat) : Prop := (5 ≤ m ∧ m ≤ 40) ∨ m = 64 ∨ m = 65
instance (m : Nat) : Decidable (ordinary m) := by unfold ordinary; infer_instance

-- The old reader routed any nonzero width 17 to image::restore,
-- which then required a valid raster. Width one is numeric.
def legacy (m r n w : Nat) : Option Nat :=
  if r ≠ 0 then none
  else if m = 17 ∧ w ≠ 0 then
    if raster n w then some 41 else none
  else if ordinary m ∧ w = 0 then some m else none

def canonical (m w : Nat) := if m = 17 ∧ 8 ≤ w then 41 else m

def dispatch (m r n w : Nat) : Option Nat :=
  let k := canonical m w
  if r ≠ 0 then none
  else if k = 41 then
    if raster n w then some 41 else none
  else if ordinary k ∧ w = 0 then some k else none

theorem backward (m r n w : Nat) (old : m ≠ 41) :
    dispatch m r n w = legacy m r n w := by
  by_cases tag : m = 17
  · subst m
    by_cases wide : 8 ≤ w
    · have nz : w ≠ 0 := by omega
      simp [dispatch,canonical,legacy,wide,nz]
    · have bad : ¬raster n w := fun h => wide h.1
      by_cases zero : w = 0 <;> simp [dispatch,canonical,legacy,wide,bad,zero]
  · simp [dispatch,canonical,legacy,tag,old]

theorem resolve (m r n w : Nat) :
    (dispatch m r n w = some 41 ↔
      r = 0 ∧ (m = 17 ∨ m = 41) ∧ raster n w) ∧
    (dispatch m r n w = some 17 ↔ r = 0 ∧ m = 17 ∧ w = 0) := by
  by_cases route : r = 0
  · subst r
    by_cases newTag : m = 41
    · subst m
      by_cases ok : raster n w <;> simp [dispatch,canonical,ok]
    rw [backward _ _ _ _ newTag]
    by_cases oldTag : m = 17
    · subst m
      by_cases plain : w = 0
      · subst w
        simp [legacy,ordinary,raster]
      · by_cases ok : raster n w <;> simp [legacy,plain,ok]
    · by_cases allow : ordinary m ∧ w = 0 <;> simp [legacy,oldTag,newTag,allow]
  · simp [dispatch,route]

-- Replace each legacy raster tag independently, including in a stream
-- with an ordinary gradient group. Payloads and group order stay fixed.
structure Group where
  mode : Nat
  route : Nat
  len : Nat
  width : Nat
  payload : List UInt8

def readWith (f : Nat → Nat → Nat → Nat → Option Nat) (g : Group) :=
  (f g.mode g.route g.len g.width, g.len, g.width, g.payload)

def migrate (g : Group) : Group := { g with mode := canonical g.mode g.width }

theorem replay (groups : List Group) (old : ∀ g ∈ groups, g.mode ≠ 41) :
    (groups.map migrate).map (readWith dispatch) = groups.map (readWith legacy) := by
  rw [List.map_map]
  apply List.map_congr_left
  intro g hg
  simp only [Function.comp_apply,readWith,migrate,← backward _ _ _ _ (old g hg)]
  have idem : canonical (canonical g.mode g.width) g.width = canonical g.mode g.width := by
    unfold canonical
    split <;> simp_all
  simp only [dispatch,idem]

-- If each existing decoder inverts its payload, migrating any number
-- of groups preserves the whole sequence of decoded groups.
theorem exact {α : Type} (decode : (Option Nat × Nat × Nat × List UInt8) → α)
    (groups : List Group) (raw : List α) (old : ∀ g ∈ groups, g.mode ≠ 41)
    (inverse : (groups.map (readWith legacy)).map decode = raw) :
    ((groups.map migrate).map (readWith dispatch)).map decode = raw := by
  rw [replay groups old, inverse]

def bytes (g : Group) := 10 + g.payload.length

theorem same_price (groups : List Group) (fixed : Nat) :
    fixed + ((groups.map migrate).map bytes).sum = fixed + (groups.map bytes).sum := by
  rw [List.map_map]
  rfl

theorem no_regression (fixed old trial : Nat) :
    fixed + min old trial ≤ fixed + old := by omega

-- Fixed cost includes outer framing, JX01 header, plan, all group
-- headers and any unmodified numeric stream. Six rates are paid once.
def combined (fixed base patch fit grad : Nat) :=
  fixed + min base patch + min fit (6 + grad)

theorem competition (fixed base patch fit grad : Nat) :
    combined fixed base patch fit grad =
      min (min (fixed+base+fit) (fixed+patch+fit))
          (min (fixed+base+6+grad) (fixed+patch+6+grad)) := by
  unfold combined
  omega

theorem calgary : combined (88+83+42086) 20009 19511 560656 560514 = 622288 := by decide
theorem canterbury : combined (88+57) 20213 19714 309112 308993 = 328858 := by decide

end JXModes
