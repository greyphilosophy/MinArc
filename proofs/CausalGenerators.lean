import Std

namespace MinArc.CausalGenerators

-- Decoder input consists solely of a recovered prefix and paid parameters.
structure Generator (α : Type) where
  need : Nat
  predict : List α → List α → List α

def forecast {α : Type} (g : Generator α) (source seed : List α) (i : Nat) :=
  if g.need ≤ (source.take i).length then some (g.predict (source.take i) seed)
  else none

theorem causal {α : Type} (g : Generator α) (x y seed : List α) (i : Nat)
    (same : x.take i = y.take i) : forecast g x seed i = forecast g y seed i := by
  simp only [forecast, same]

theorem unavailable {α : Type} (g : Generator α) (x seed : List α) (i : Nat)
    (early : i < g.need) : forecast g x seed i = none := by
  simp only [forecast, List.length_take]
  exact if_neg (Nat.not_le.mpr (Nat.lt_of_le_of_lt (Nat.min_le_left _ _) early))

theorem majority (a b c : Bool) :
    (a ^^ ((a ^^ b) && (a ^^ c))) = ((a && b) || (a && c) || (b && c)) := by
  cases a <;> cases b <;> cases c <;> decide

theorem inverse {n : Nat} (x p : BitVec n) : (x ^^^ p) ^^^ p = x := by
  simp [BitVec.xor_assoc]

structure Edge where
  start : Nat
  stop : Nat
  seed : Nat
  residual : Nat

def cost (e : Edge) := 3 + e.seed + e.residual

inductive Route (menu : List Edge) : Nat → Nat → Nat → Prop where
  | done (i) : Route menu i i 0
  | step {e j k} : e ∈ menu → e.start < e.stop → Route menu e.stop j k →
      Route menu e.start j (cost e + k)

def Valid (menu : List Edge) (d : Nat → Nat) :=
  ∀ e ∈ menu, d e.stop ≤ d e.start + cost e

theorem lower {menu : List Edge} {i j n : Nat} {d : Nat → Nat}
    (ok : Valid menu d) (path : Route menu i j n) : d j ≤ d i + n := by
  induction path with
  | done => simp
  | step mem _ _ ih =>
    have := ok _ mem
    omega

theorem optimum {menu : List Edge} {j n : Nat} {d : Nat → Nat}
    (ok : Valid menu d) (zero : d 0 = 0) (tight : d j = n)
    (path : Route menu 0 j n) :
    Route menu 0 j n ∧ ∀ k, Route menu 0 j k → n ≤ k := by
  refine ⟨path, ?_⟩
  intro k other
  have := lower ok other
  omega

-- A useful local saving may disappear in competition with another member.
def archive (prior packet : Nat) := min prior (48 + 40 + packet)
theorem retain (prior packet : Nat) : archive prior packet ≤ prior := Nat.min_le_left _ _

theorem marginal (prior withFamily withoutFamily : Nat) (h : withFamily ≤ withoutFamily) :
    archive prior withoutFamily - archive prior withFamily ≤ withoutFamily - withFamily := by
  unfold archive
  omega

theorem breakEven (prior packet : Nat) :
    archive prior packet < prior ↔ 88 + packet < prior := by
  unfold archive
  omega

-- All prices below include framing. Ties retain the incumbent.
theorem requiredSavings (prior candidate saved : Nat)
    (limited : saved ≤ candidate) :
    candidate - saved < prior ↔ candidate + 1 - prior ≤ saved := by
  omega

theorem noWinFromSubset (prior fixed variablePart : Nat)
    (bound : prior ≤ fixed) : min prior (fixed + variablePart) = prior := by
  omega

end MinArc.CausalGenerators
