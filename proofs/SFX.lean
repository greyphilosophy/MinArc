import Std

namespace MinArc.SFX

inductive Kind where
  | literal | period | lz
  | order0 | order1 | order2 | order4 | delta0 | delta1 | delta2 | delta4
  | OCM1 | OCM4 | OC5A | OCSW | compactSwitch
  deriving DecidableEq

def priorRoutes (n : Nat) : List Kind :=
  if n = 0 then [.literal] else
  [.literal,.period,.lz,.order0,.order1,.order2,.order4,.delta0,.delta1,.delta2,.delta4] ++
  (if 4096 ≤ n ∧ n ≤ 67108864 then [.OCM1] else []) ++
  if 1048576 ≤ n ∧ n ≤ 67108864 then [.OCM4,.OC5A,.OCSW] else []

def routes (n : Nat) : List Kind :=
  priorRoutes n ++
    if 1048576 ≤ n ∧ n ≤ 67108864 then [.compactSwitch] else []

theorem retain {n : Nat} {k : Kind} (old : k ∈ priorRoutes n) : k ∈ routes n :=
  List.mem_append.mpr (.inl old)

structure Row where
  kind : Kind
  reader : Nat
  payload : Nat

def price (r : Row) := r.reader + r.payload

def check (n : Nat) (rows : List Row) (i bytes : Nat) : Bool :=
  decide (rows.map Row.kind = routes n) &&
  (rows[i]?.map price == some bytes) &&
  rows.all (fun r => decide (bytes ≤ price r))

theorem sound {n i bytes : Nat} {rows : List Row} (ok : check n rows i bytes = true) :
    rows.map Row.kind = routes n ∧
    (∃ r ∈ rows, rows[i]? = some r ∧ price r = bytes) ∧
    ∀ r ∈ rows, bytes ≤ price r := by
  simp [check, List.all_eq_true] at ok
  refine ⟨ok.1.1, ?_, ok.2⟩
  cases h : rows[i]? with
  | none => simp [h] at ok
  | some r =>
    exact ⟨r, List.mem_of_getElem? h, rfl, by simpa [h] using ok.1.2⟩

-- One reproducible image per route in a fixed build environment. Native
-- execution and file measurement establish the two premises externally.
theorem optimal {n i bytes : Nat} {rows : List Row} (ok : check n rows i bytes = true)
    (size : Kind → Nat) (exactRecovery : Kind → Prop)
    (measured : ∀ r ∈ rows, size r.kind = price r)
    (tested : ∀ r ∈ rows, exactRecovery r.kind) :
    (∃ k ∈ routes n, exactRecovery k ∧ size k = bytes) ∧
    ∀ k ∈ routes n, bytes ≤ size k := by
  obtain ⟨eq, ⟨r, hr, _, hp⟩, least⟩ := sound ok
  rw [← eq]
  refine ⟨⟨r.kind,List.mem_map_of_mem hr,tested r hr,(measured r hr).trans hp⟩,?_⟩
  intro k hk
  obtain ⟨s, hs, rfl⟩ := List.mem_map.mp hk
  rw [measured s hs]
  exact least s hs

-- The native OCSW route remains eligible, even if the compact one loses.
theorem noRegression {n i bytes : Nat} {rows : List Row} (ok : check n rows i bytes = true)
    (size : Kind → Nat) (measured : ∀ r ∈ rows, size r.kind = price r)
    {k : Kind} (old : k ∈ priorRoutes n) : bytes ≤ size k := by
  have h := optimal ok size (fun _ => True) measured (by simp)
  exact h.2 k (retain old)

-- A challenger pays for its complete reader. Keeping the previous image
-- verbatim incurs no outer selector or shared wrapper.
theorem extend (prior reader payload : Nat) :
    min prior (reader+payload) ≤ prior ∧
    (min prior (reader+payload) < prior ↔ reader+payload < prior) := by omega

-- A lower potential that respects every legal token edge is a certificate
-- for a shortest parse if an actual path attains the bound.
inductive Path (edge : Nat → Nat → Nat → Prop) : Nat → Nat → Nat → Prop
  | stop (i) : Path edge i i 0
  | step {i j k c d} : edge i j c → Path edge j k d → Path edge i k (c+d)

theorem tokenBound {edge : Nat → Nat → Nat → Prop} (potential : Nat → Nat)
    (feasible : ∀ i j c, edge i j c → potential j ≤ potential i + c)
    {i j cost} (path : Path edge i j cost) : potential j ≤ potential i + cost := by
  induction path with
  | stop => omega
  | step h _ ih =>
    have := feasible _ _ _ h
    omega

end MinArc.SFX
