import Std

namespace InverseRouter.Correction

-- A layer sees only the decoded prefix and the previous forecast. Fin 32768
-- uses the same probability index as the trajectory replay. History can
-- reconstruct any deterministic online state, including past residuals.
abbrev Forecast := List Bool → Fin 32768

structure Layer where
  kernel : Nat
  payload : Nat
  refine : List Bool → Fin 32768 → Fin 32768

def applyLayers (base : Forecast) (layers : List Layer) : Forecast :=
  fun history => layers.foldl (fun p l => l.refine history p) (base history)

theorem extend (base : Forecast) (ls : List Layer) (l : Layer) (h : List Bool) :
    applyLayers base (ls ++ [l]) h = l.refine h (applyLayers base ls h) := by
  simp [applyLayers]

-- All prices are bytes. Kernel IDs denote shared implementations.
-- Supply the actual whole-stream price for a fixed document, including
-- termination. The additive reader layout is optional for the checker.
structure Layout where
  base : Forecast
  fixed : Nat
  kernelBytes : Nat → Nat
  stream : Forecast → Nat

def reader (m : Layout) (ls : List Layer) : Nat :=
  m.fixed + ((ls.map Layer.kernel).eraseDups.map m.kernelBytes).sum +
    (ls.map Layer.payload).sum

def total (m : Layout) (ls : List Layer) : Nat :=
  reader m ls + m.stream (applyLayers m.base ls)

theorem reuse (m : Layout) (a b : Layer) (h : a.kernel = b.kernel) :
    reader m [a,b] = reader m [a] + b.payload := by
  simp [reader, List.eraseDups, List.eraseDups.loop, h, Nat.add_assoc]

theorem profitable (m : Layout) (ls : List Layer) :
    total m ls < total m [] ↔
      m.stream (applyLayers m.base ls) + (reader m ls - m.fixed) <
        m.stream (applyLayers m.base []) := by
  have h : m.fixed ≤ reader m ls := by unfold reader; omega
  have e : reader m [] = m.fixed := by simp [reader, List.eraseDups, List.eraseDups.loop]
  unfold total
  rw [e]
  omega

-- A different price function can use exact packed executable sizes,
-- including nonadditive interactions between layers.
variable {α : Type} (price : List α → Nat) (bank : List α)

def check (limit : Nat) (path : List α) : Nat → Bool
  | 0 => decide (limit ≤ price path)
  | d+1 => decide (limit ≤ price path) &&
      bank.all (fun a => check limit (path ++ [a]) d)

def covers (limit : Nat) (path : List α) (d : Nat) : Prop :=
  ∀ xs : List α, xs.length ≤ d → (∀ a ∈ xs, a ∈ bank) →
    limit ≤ price (path ++ xs)

theorem exactCheck (limit : Nat) (path : List α) (d : Nat) :
    check price bank limit path d = true ↔ covers price bank limit path d := by
  induction d generalizing path with
  | zero =>
    simp [check, covers]
  | succ d ih =>
    simp only [check, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true, ih]
    constructor
    · rintro ⟨here, children⟩ xs len allowed
      cases xs with
      | nil => simpa using here
      | cons a xs =>
        have child := children a (allowed a (by simp)) xs
          (by simpa using len) (fun b hb => allowed b (by simp [hb]))
        simpa using child
    · intro all
      constructor
      · simpa using all [] (by simp) (by simp)
      · intro a ha xs len allowed
        have child := all (a :: xs) (by simpa using len) (by
          intro b hb
          rcases List.mem_cons.mp hb with rfl | h
          · exact ha
          · exact allowed b h)
        simpa using child

-- A certificate for a subtree may replace enumeration if a lower bound
-- holds for EVERY descendant. Current stream size alone is not such a bound.
theorem prune (limit floor : Nat) (path : List α) (d : Nat)
    (bound : covers price bank floor path d) (h : limit ≤ floor) :
    check price bank limit path d = true := by
  apply (exactCheck price bank limit path d).mpr
  exact fun xs len ok => Nat.le_trans h (bound xs len ok)

-- Build the signed residual trace on already decoded bits. The prediction
-- index p represents (2*p+1)/65536. No target bit is passed to the forecast.
def residuals (f : Forecast) (history : List Bool) : List Int :=
  history.zipIdx.map fun (y,i) =>
    (if y then 65536 else 0 : Int) - (2 * Int.ofNat (f (history.take i)).val + 1)

def learned (f : Forecast) (update : List Int → Fin 32768 → Fin 32768) : Forecast :=
  fun history => update (residuals f history) (f history)

theorem residualLayer (f : Forecast) (update : List Int → Fin 32768 → Fin 32768)
    (id bytes : Nat) :
    applyLayers f [⟨id, bytes, fun h p => update (residuals f h) p⟩] =
      learned f update := rfl
-- Recompute errors of the immediately preceding predictor at every depth.
-- Represent each invocation by a layer whose captured teacher is generated
-- from the prior layers. The layout must charge any depth or routing data.
def stack (f : Forecast) (u : List Int → Fin 32768 → Fin 32768)
    (id bytes : Nat) : Nat → List Layer
  | 0 => []
  | n+1 => stack (learned f u) u id bytes n |>.cons
      ⟨id, bytes, fun h p => u (residuals f h) p⟩

def iterateCorrection (f : Forecast) (u : List Int → Fin 32768 → Fin 32768) :
    Nat → Forecast
  | 0 => f
  | n+1 => iterateCorrection (learned f u) u n

theorem stackCorrect (f : Forecast) (u : List Int → Fin 32768 → Fin 32768)
    (id bytes n : Nat) :
    applyLayers f (stack f u id bytes n) = iterateCorrection f u n := by
  induction n generalizing f with
  | zero => rfl
  | succ n ih =>
    rw [iterateCorrection]
    exact ih (learned f u)


-- Synthetic byte prices, not a Calgary measurement. Reuse the same
-- correction twice. A 6-byte kernel and 1 byte per invocation buy
-- 5 stream bytes per step for two steps, then saturate.
namespace Example

def bump : Layer := ⟨0, 1, fun _ p => ⟨min 32767 (p.val + 1), by omega⟩⟩
def model : Layout :=
  ⟨fun _ => 0, 20, fun _ => 6, fun f => 100 - 5 * min 2 (f []).val⟩

theorem localTrap :
    total model [] = 120 ∧ total model [bump] = 122 ∧
    total model [bump,bump] = 118 ∧
    check (total model) [bump] 120 [] 1 = true ∧
    check (total model) [bump] 120 [] 2 = false := by decide

theorem boundedMinimum :
    covers (total model) [bump] (total model [bump,bump]) [] 4 :=
  (exactCheck _ _ _ _ _).mp (by decide)

example : residuals (fun _ => 16384) [true,false] = [32767,-32769] := by decide

end Example
end InverseRouter.Correction
