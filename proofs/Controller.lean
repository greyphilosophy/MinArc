import proofs.TransformBytes

namespace MinArc.Controller
open MinArc.TransformBytes

-- Signatures include the chosen path, its serialized prefix price and span.
def cost (p : List Op) (xs : Bytes) :=
  1 + p.length + quote xs.length (run p xs)

def signature (p : List Op) (xs : Bytes) :=
  let sample := xs.take 512
  (sample.length, cost p sample, p)

theorem causalSignature (p : List Op) (x y : Bytes)
    (same : x.take 512 = y.take 512) : signature p x = signature p y := by
  simp only [signature, same]

-- Signed forecasts are only used for scheduling.
def estimate (normalized : List Nat) (n : Nat) :=
  1 + normalized.sum * n / (4096 * normalized.length)
def gain (prior expected : Nat) : Int := (prior : Int) - expected

def escalate (prior expected pages : Nat) : Prop := expected + pages < prior

theorem gainGate (prior expected pages : Nat) :
    escalate prior expected pages ↔ (pages : Int) < gain prior expected := by
  unfold escalate gain
  omega

-- The extra search has at most eight independent beam roots.
def schedule (roots : List Nat) (prior expected pages : Nat) :=
  if expected + pages < prior then roots.take 8 else []

theorem bounded (roots : List Nat) (prior expected pages : Nat) :
    (schedule roots prior expected pages).length ≤ 8 := by
  unfold schedule
  split <;> simp <;> omega

theorem noRegression (prior proposal : Nat) (enabled : Bool) :
    (if enabled && decide (proposal < prior) then proposal else prior) ≤ prior := by
  split
  · rename_i h
    simp at h
    exact Nat.le_of_lt h.2
  · exact Nat.le_refl _

-- Identical observations on this page admit a common continuation.
-- No inference is made from equal signatures on distinct pages.
theorem alias (p q tail : List Op) (x : Bytes)
    (same : run p x = run q x) (cheaper : p.length ≤ q.length) :
    cost (p ++ tail) x ≤ cost (q ++ tail) x := by
  simp only [cost, List.length_append, runAppend, same]
  omega

theorem cachedRecovery (x y : Bytes) (p : List Op) (same : x = y) :
    restore p (run p x) = y := (restoreRun p x).trans same

-- Lift prefix quotes over all allowed terminal paths, then over all pages.
def probe (p : List Op) (x : Bytes) :=
  1 + p.length + quote x.length (run p (x.take 1024))

theorem safePage (x : Bytes) (p : List Op) (lower : Nat)
    (covers : ∀ q : List Op, q.length ≤ 1 → lower ≤ probe q x)
    (allowed : p.length ≤ 1) : lower ≤ cost p x := by
  exact Nat.le_trans (covers p allowed) (Nat.add_le_add_left (prefixBound p 1024 x) _)

theorem aggregate (rows : List (Nat × Nat))
    (valid : ∀ r ∈ rows, r.1 ≤ r.2) :
    (rows.map Prod.fst).sum ≤ (rows.map Prod.snd).sum := by
  induction rows with
  | nil => exact Nat.le_refl _
  | cons r rs ih =>
    have head := valid r (by simp)
    have rest := ih (fun a h => valid a (by simp [h]))
    simp only [List.map_cons, List.sum_cons]
    omega

theorem prune (rows : List (Nat × Nat)) (prior overhead unvisited : Nat)
    (valid : ∀ r ∈ rows, r.1 ≤ r.2)
    (stop : prior ≤ 1 + (rows.map Prod.fst).sum) :
    overhead + prior ≤ overhead + (1 + (rows.map Prod.snd).sum + unvisited) := by
  have := aggregate rows valid
  omega

-- Minimum over all combinations of independent pages follows from local
-- minima. The winner must also be available on every page.
theorem independent (prices : List (Nat × Nat)) (tag frame header : Nat)
    (optimal : ∀ r ∈ prices, r.1 ≤ r.2) :
    header + frame + tag + (prices.map Prod.fst).sum ≤
    header + frame + tag + (prices.map Prod.snd).sum :=
  Nat.add_le_add_left (aggregate prices optimal) _

-- Entries are the native packet, online model, experts, joint, image,
-- splice and shallow V lower bound, seeded by literal storage. Here the
-- minimum is attained by the measured image member. Measurements and
-- replay are external, not Lean axioms about the corpus.
def calgary := [811327,654269,635160,622698,622200,2955364,623481]
def canterbury := [439928,362380,336792,329269,328770,2771290,329576]

theorem calgaryReceipt :
    622200 ∈ calgary ∧ 48 + 40 + calgary.foldl min 3141623 = 622288 ∧
    623481 ≤ 2413109 := by decide

theorem canterburyReceipt :
    328770 ∈ canterbury ∧ 48 + 40 + canterbury.foldl min 2810785 = 328858 ∧
    329576 ≤ 1898396 := by decide

end MinArc.Controller
