import Std

namespace MinArc.SFX

inductive Kind where
  | neuralMatch | neuralSparse | synth8 | synth16 | synth32
  | literal | period | lz
  | order0 | order1 | order2 | order4 | delta0 | delta1 | delta2 | delta4
  | OCM1 | OCM4 | OC5A | OCSW | compactSwitch
  | sharedOrder | adaptiveNumbers | records | spatial | recursive
  | failureHistory | hierarchical | markov | implicitRecords | formatStream
  | guildLz | guildOrder0 | guildOrder1
  | numericalLz | numericalOrder0 | numericalOrder1
  | numericalFoldLz | numericalFoldOrder0 | numericalFoldOrder1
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

def checkTable (menu : List Kind) (rows : List Row) (i bytes : Nat) : Bool :=
  decide (rows.map Row.kind = menu) &&
  (rows[i]?.map price == some bytes) &&
  rows.all (fun r => decide (bytes ≤ price r))

theorem soundTable {menu : List Kind} {i bytes : Nat} {rows : List Row} (ok : checkTable menu rows i bytes = true) :
    rows.map Row.kind = menu ∧
    (∃ r ∈ rows, rows[i]? = some r ∧ price r = bytes) ∧
    ∀ r ∈ rows, bytes ≤ price r := by
  simp [checkTable, List.all_eq_true] at ok
  refine ⟨ok.1.1, ?_, ok.2⟩
  cases h : rows[i]? with
  | none => simp [h] at ok
  | some r =>
    exact ⟨r, List.mem_of_getElem? h, rfl, by simpa [h] using ok.1.2⟩

-- One reproducible image per route in a fixed build environment. Native
-- execution and file measurement establish the two premises externally.
theorem optimalTable {menu : List Kind} {i bytes : Nat} {rows : List Row} (ok : checkTable menu rows i bytes = true)
    (size : Kind → Nat) (exactRecovery : Kind → Prop)
    (measured : ∀ r ∈ rows, size r.kind = price r)
    (tested : ∀ r ∈ rows, exactRecovery r.kind) :
    (∃ k ∈ menu, exactRecovery k ∧ size k = bytes) ∧
    ∀ k ∈ menu, bytes ≤ size k := by
  obtain ⟨eq, ⟨r, hr, _, hp⟩, least⟩ := soundTable ok
  rw [← eq]
  refine ⟨⟨r.kind,List.mem_map_of_mem hr,tested r hr,(measured r hr).trans hp⟩,?_⟩
  intro k hk
  obtain ⟨s, hs, rfl⟩ := List.mem_map.mp hk
  rw [measured s hs]
  exact least s hs

def structuredRoutes (n : Nat) : List Kind :=
  routes n ++ [.sharedOrder, .adaptiveNumbers, .records, .spatial, .recursive]

def check (n : Nat) := checkTable (routes n)
def checkStructured (n : Nat) := checkTable (structuredRoutes n)

def causalRoutes (n : Nat) : List Kind :=
  structuredRoutes n ++ [.failureHistory, .hierarchical, .markov, .implicitRecords, .formatStream]

def guildRoutes (n : Nat) : List Kind :=
  if 8192 ≤ n ∧ n ≤ 67108864 then [.guildLz, .guildOrder0, .guildOrder1] else []

def checkGuild (base : Nat → List Kind) (n : Nat) :=
  checkTable (base n ++ guildRoutes n)

theorem guildNoRegression {base : Nat → List Kind} {n i bytes : Nat} {rows : List Row}
    (ok : checkGuild base n rows i bytes = true)
    (size : Kind → Nat) (measured : ∀ r ∈ rows, size r.kind = price r)
    {k : Kind} (old : k ∈ base n) : bytes ≤ size k := by
  have h := optimalTable ok size (fun _ => True) measured (by simp)
  exact h.2 k (List.mem_append.mpr (.inl old))

def numericalRoutes (n : Nat) : List Kind :=
  if 8192 ≤ n ∧ n ≤ 67108864 then
    [.numericalLz, .numericalOrder0, .numericalOrder1,
     .numericalFoldLz, .numericalFoldOrder0, .numericalFoldOrder1] else []

def checkNumerical (base : Nat → List Kind) (n : Nat) :=
  checkTable ((base n ++ guildRoutes n) ++ numericalRoutes n)

-- A separate coordinate for every distinct modal continuation, across
-- eight experts. This is a bound for that encoding of the routing table.
def widthFor (rank : Nat) := if rank ≤ 64 then 8 else if rank ≤ 128 then 16 else 32

def synthesis (rank : Nat) : Kind :=
  if rank ≤ 64 then .synth8 else if rank ≤ 128 then .synth16 else .synth32

theorem coordinateFits {rank id : Nat} (bounded : rank ≤ 256) (valid : id < rank) :
    id < 8 * widthFor rank := by
  unfold widthFor
  split
  · omega
  · split <;> omega

theorem leastFeasibleWidth {rank w : Nat} (menu : w = 8 ∨ w = 16 ∨ w = 32)
    (fits : rank ≤ 8 * w) : widthFor rank ≤ w := by
  unfold widthFor
  split
  · omega
  · split <;> omega

-- A peak is selected by squared magnitude, avoiding any square root.
def power (x y : Int) := x*x + y*y

def stronger (a b : Int × Int) :=
  if power a.1 a.2 < power b.1 b.2 then b else a

theorem spectralPeak (a b : Int × Int) :
    let c := stronger a b
    power a.1 a.2 ≤ power c.1 c.2 ∧ power b.1 b.2 ≤ power c.1 c.2 := by
  unfold stronger
  split <;> simp only <;> omega

-- At most three active quadrature pairs. The implementation truncates
-- toward zero, so the absolute displacement is bounded by this quotient.
def correctionBound (room : Nat) := (6 * 8192 * 8 / 128) * room / 32768

theorem spectralInterior {p : Nat} (lo : 1 ≤ p) (hi : p < 65536) :
    let d := correctionBound (min p (65536-p))
    d < p ∧ p + d < 65536 := by
  simp only [correctionBound]
  omega

def boundaryWord (cut overlap span : Nat) :=
  2 * cut + if span ≤ 2 * overlap then 1 else 0

theorem inheritReplay (cut overlap span : Nat) :
    boundaryWord cut overlap span / 2 = cut ∧
    (boundaryWord cut overlap span % 2 = 1 ↔ span ≤ 2 * overlap) := by
  unfold boundaryWord
  split <;> omega

-- Weights are expressed in half units so no rounding premise is needed.
def inheritedHead (keep : Bool) (w : Int) := if keep then 2*w else w

theorem inheritanceNonexpanding (keep : Bool) (w : Int) :
    (inheritedHead keep w).natAbs ≤ 2*w.natAbs := by
  cases keep <;> simp [inheritedHead] <;> omega

def generalRoutes (base : Nat → List Kind) (rank n : Nat) : List Kind :=
  ((base n ++ guildRoutes n) ++ numericalRoutes n) ++
    if 32768 ≤ n ∧ n ≤ 67108864 then
      [.neuralMatch, .neuralSparse, synthesis rank] else []

def checkGeneral (base : Nat → List Kind) (rank n : Nat) (rows : List Row) (i bytes : Nat) :=
  decide (1 ≤ rank ∧ rank ≤ 256) && checkTable (generalRoutes base rank n) rows i bytes

theorem generalNoRegression {base : Nat → List Kind} {rank n i bytes : Nat} {rows : List Row}
    (ok : checkGeneral base rank n rows i bytes = true)
    (size : Kind → Nat) (measured : ∀ r ∈ rows, size r.kind = price r)
    {k : Kind} (old : k ∈ (base n ++ guildRoutes n) ++ numericalRoutes n) :
    bytes ≤ size k := by
  have h := optimalTable (Bool.and_eq_true_iff.mp ok).2 size (fun _ => True) measured (by simp)
  exact h.2 k (List.mem_append.mpr (.inl old))

theorem numericalNoRegression {base : Nat → List Kind} {n i bytes : Nat} {rows : List Row}
    (ok : checkNumerical base n rows i bytes = true)
    (size : Kind → Nat) (measured : ∀ r ∈ rows, size r.kind = price r)
    {k : Kind} (old : k ∈ base n ++ guildRoutes n) : bytes ≤ size k := by
  have h := optimalTable ok size (fun _ => True) measured (by simp)
  exact h.2 k (List.mem_append.mpr (.inl old))

def checkCausal (n : Nat) := checkTable (causalRoutes n)

theorem causalNoRegression {n i bytes : Nat} {rows : List Row}
    (ok : checkCausal n rows i bytes = true)
    (size : Kind → Nat) (measured : ∀ r ∈ rows, size r.kind = price r)
    {k : Kind} (old : k ∈ structuredRoutes n) : bytes ≤ size k := by
  have h := optimalTable ok size (fun _ => True) measured (by simp)
  exact h.2 k (List.mem_append.mpr (.inl old))

theorem structuredNoRegression {n i bytes : Nat} {rows : List Row}
    (ok : checkStructured n rows i bytes = true)
    (size : Kind → Nat) (measured : ∀ r ∈ rows, size r.kind = price r)
    {k : Kind} (old : k ∈ routes n) : bytes ≤ size k := by
  have h := optimalTable ok size (fun _ => True) measured (by simp)
  exact h.2 k (List.mem_append.mpr (.inl old))

theorem sound {n i bytes : Nat} {rows : List Row} (ok : check n rows i bytes = true) :
    rows.map Row.kind = routes n ∧
    (∃ r ∈ rows, rows[i]? = some r ∧ price r = bytes) ∧
    ∀ r ∈ rows, bytes ≤ price r := by
  exact soundTable ok

theorem optimal {n i bytes : Nat} {rows : List Row} (ok : check n rows i bytes = true)
    (size : Kind → Nat) (exactRecovery : Kind → Prop)
    (measured : ∀ r ∈ rows, size r.kind = price r)
    (tested : ∀ r ∈ rows, exactRecovery r.kind) :
    (∃ k ∈ routes n, exactRecovery k ∧ size k = bytes) ∧
    ∀ k ∈ routes n, bytes ≤ size k := by
  exact optimalTable ok size exactRecovery measured tested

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
