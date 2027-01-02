import Twelve

/- Shared Wj structure of the 511909 and 507906 Calgary entries.
   Integer numerators model the ideal gate algebra at a common scale.
   This does not assert floating-point equivalence to either decoder. -/
namespace MinArc.ChampionGates

abbrev Lane := Fin 512
abbrev Head := Fin 4
abbrev Bank := Fin 3
abbrev State := Lane → Int
abbrev Dense := Bank → Lane → Lane → Int

def affine (w : Dense) (bias : Bank → State) (x : State) (b : Bank) (i : Lane) :=
  bias b i + ((List.finRange 512).map fun j => w b i j * x j).sum

theorem dimensions : 4 * 512 * (3 * 512) = 3145728 ∧
    80 * (4 * 512) = 163840 ∧ 22000 * 80 = 1760000 := by decide

-- A diagonal matrix has no off-lane terms. The full parameter space
-- strictly contains these matrices, independent of trained values.
def diagonal (d : Bank → State) : Dense :=
  fun b i j => if i = j then d b i else 0

theorem strictlyMoreMatrices :
    ∃ w : Dense, ∀ d, w ≠ diagonal d := by
  refine ⟨fun _ _ _ => 1, ?_⟩
  intro d h
  have bad := congrFun (congrFun (congrFun h 0) 0) 1
  simp [diagonal] at bad

-- G is the clamped activation. For gate inputs the source uses
-- I(z) = (1 + G(z/2))/2, and |G| ≤ 1999/2000 in ideal arithmetic.
def gate (s g : Int) := s + g

theorem gateInterior (s g : Int) (hs : 0 < s)
    (lo : -1999*s ≤ 2000*g) (hi : 2000*g ≤ 1999*s) :
    0 < gate s g ∧ gate s g < 2*s := by unfold gate; omega

-- Divide by den to recover the convex blend. No rounded division here.
def blend (den keep old candidate : Int) :=
  keep * old + (den - keep) * candidate

theorem memoryHull (d k x v a b : Int) (hk : 0 ≤ k) (hd : k ≤ d)
    (hx : a ≤ x ∧ x ≤ b) (hv : a ≤ v ∧ v ≤ b) :
    d*a ≤ blend d k x v ∧ blend d k x v ≤ d*b := by
  have hn : 0 ≤ d-k := by omega
  have lo := Int.add_le_add (Int.mul_le_mul_of_nonneg_left hx.1 hk)
    (Int.mul_le_mul_of_nonneg_left hv.1 hn)
  have hi := Int.add_le_add (Int.mul_le_mul_of_nonneg_left hx.2 hk)
    (Int.mul_le_mul_of_nonneg_left hv.2 hn)
  unfold blend
  simp only [Int.sub_mul] at *
  omega

-- Fixed carry is a special case of the *blend*, not an identification
-- of MinArc's softsign transition with a champion cell.
theorem fixedCarry (x v : Int) : blend 4 3 x v = 3*x + v := by
  unfold blend; omega

-- With identical old/candidate values no fixed gate can reproduce both.
theorem adaptiveWitness : ¬ ∃ k : Int,
    blend 4 k 4 0 = blend 4 1 4 0 ∧
    blend 4 k 4 0 = blend 4 3 4 0 := by
  unfold blend; omega

structure Cell where
  memory : State
  visible : State

-- A factor of 2*s remains in both output numerators. The activation
-- callback resupplies scaled G values, including the forget bias.
def step (s : Int) (w : Dense) (bias : Bank → State) (prev : Cell)
    (activate : Bank → Lane → Int → Int) (expose : Int → Int) : Cell :=
  let z := fun b i => activate b i (affine w bias prev.visible b i)
  let mem := fun i => blend (2*s) (gate s (z 1 i)) (prev.memory i) (z 0 i)
  ⟨mem, fun i => expose (mem i) * gate s (z 2 i)⟩

theorem stepMemory (s : Int) (w : Dense) (bias : Bank → State) (prev : Cell)
    (act : Bank → Lane → Int → Int) (expose : Int → Int) (i : Lane) (hs : 0 < s)
    (old : -s ≤ prev.memory i ∧ prev.memory i ≤ s)
    (clip : ∀ b t, -1999*s ≤ 2000*act b i t ∧ 2000*act b i t ≤ 1999*s) :
    let m := (step s w bias prev act expose).memory i
    (2*s)*(-s) ≤ m ∧ m ≤ (2*s)*s := by
  have c := clip 1 (affine w bias prev.visible 1 i)
  have k := gateInterior s _ hs c.1 c.2
  have v := clip 0 (affine w bias prev.visible 0 i)
  exact memoryHull _ _ _ _ _ _ (Int.le_of_lt k.1) (Int.le_of_lt k.2) old (by dsimp; omega)

-- The text-mode rolling window after progress bytes. The binary mode
-- instead resets the window and stride to 16 and 8.
def stride (progress : Nat) := min 20 (4 + progress / 2500)
def window (progress : Nat) := max 12 (stride progress * 2)

theorem windowSafe (progress : Nat) :
    4 ≤ stride progress ∧ stride progress ≤ 20 ∧
    stride progress ≤ window progress ∧ window progress ≤ 40 ∧
    window progress - stride progress + 1 ≤ 49 ∧
    window progress - stride progress ≤ window (progress + stride progress) := by
  unfold window stride; omega

-- Epstein's 529104 text path uses the same initial window but a
-- different overlap schedule. Progress counts bytes credited to updates.
def epsteinStride (progress : Nat) := min 16 (4 + progress / 2500)
def epsteinWindow (progress : Nat) := 3 * epsteinStride progress

theorem epsteinWindowSafe (progress : Nat) :
    4 ≤ epsteinStride progress ∧ epsteinStride progress ≤ 16 ∧
    epsteinStride progress ≤ epsteinWindow progress ∧
    epsteinWindow progress + 1 ≤ 49 ∧
    epsteinWindow progress - epsteinStride progress ≤
      epsteinWindow (progress + epsteinStride progress) := by
  unfold epsteinWindow epsteinStride
  omega

theorem matureSchedules (progress : Nat) (h : 40000 ≤ progress) :
    epsteinWindow progress = 48 ∧ epsteinStride progress = 16 ∧
    window progress = 40 ∧ stride progress = 20 := by
  unfold epsteinWindow epsteinStride window stride
  omega

-- Two different source tests select the same auxiliary objective on
-- the four seeds. This says nothing about other initialization choices.
def seeds : List Nat := [1962, 3188, 8705, 5748]
def aux511 (seed : Nat) := seed == 3188 || seed == 8705
def aux507 (seed : Nat) := decide (seed % 3 > 0)
theorem sameAuxiliary : seeds.map aux511 = seeds.map aux507 ∧
    seeds.map aux507 = [false,true,true,false] := by decide

-- A delayed auxiliary target may use a later byte in an already decoded
-- window. It receives no suffix of the stream still to be decoded.
structure Learner (S : Type) where
  predict : S → Nat
  target : List UInt8 → Nat
  update : S → UInt8 → Nat → S

variable {S : Type}
def advance (l : Learner S) (s : S) (seen : List UInt8) (x : UInt8) :=
  l.update s x (l.target (x :: seen))

def run (l : Learner S) (s : S) (seen : List UInt8) : List UInt8 → List Nat × S
  | [] => ([],s)
  | x::xs =>
    let next := run l (advance l s seen x) (x::seen) xs
    (l.predict s :: next.1,next.2)

theorem prefixCausal (l : Learner S) (s : S) (seen past future : List UInt8) :
    (run l s seen (past ++ future)).1.take past.length = (run l s seen past).1 := by
  induction past generalizing s seen with
  | nil => simp [run]
  | cons x xs ih => simp [run,ih]

-- Round trip for any coder with a synchronized one-symbol inverse.
-- Only bytes and the current prediction are supplied to the coding layer.
variable {Packet : Type}
def send (l : Learner S) (enc : Nat → UInt8 → Packet)
    (s : S) (seen : List UInt8) : List UInt8 → List Packet
  | [] => []
  | x::xs => enc (l.predict s) x :: send l enc (advance l s seen x) (x::seen) xs

def receive (l : Learner S) (dec : Nat → Packet → UInt8)
    (s : S) (seen : List UInt8) : List Packet → List UInt8 × S
  | [] => ([],s)
  | p::ps =>
    let x := dec (l.predict s) p
    let tail := receive l dec (advance l s seen x) (x::seen) ps
    (x::tail.1,tail.2)

theorem synchronized (l : Learner S) (enc : Nat → UInt8 → Packet)
    (dec : Nat → Packet → UInt8) (inverse : ∀ p x, dec p (enc p x) = x)
    (s : S) (seen xs : List UInt8) :
    receive l dec s seen (send l enc s seen xs) = (xs,(run l s seen xs).2) := by
  induction xs generalizing s seen with
  | nil => rfl
  | cons x xs ih => simp [send,receive,inverse,ih,run]

-- Extend the actual twelve-forecast theorem with an extra charge on
-- each aligned event. The new charge may be outside the old range.
open MinArc.Twelve
structure Extra where
  old : Event
  newCharge : Nat

def gain (x : Extra) := x.old.charge x.old.best - x.newCharge
def expanded (x : Extra) := min (x.old.charge x.old.best) x.newCharge

theorem gainIdentity (xs : List Extra) :
    (xs.map expanded).sum + (xs.map gain).sum =
      minimumCharge (xs.map Extra.old) := by
  induction xs with
  | nil => rfl
  | cons a xs ih =>
    simp only [minimumCharge, List.map_cons, List.sum_cons] at *
    unfold expanded gain at *
    omega

-- Actual selected cost may exceed the expanded oracle charge. The
-- external coder envelope and the pinned old charge are explicit.
theorem necessaryGain (xs : List Extra) (main reader target : Nat)
    (receipt : minimumCharge (xs.map Extra.old) = 62547020749018)
    (env : (xs.map expanded).sum ≤ main * 134217728)
    (win : main + reader + 61369 < target) :
    62547020749018 + (reader + 61370) * 134217728 ≤
      (xs.map gain).sum + target * 134217728 := by
  have h := gainIdentity xs
  omega

-- Even an oracle needs new signal if the existing 61,369 fixed bytes
-- are retained. The two targets are archive sizes, not ELF measurements.
theorem targets (xs : List Extra) (main reader : Nat)
    (receipt : minimumCharge (xs.map Extra.old) = 62547020749018)
    (env : (xs.map expanded).sum ≤ main * 134217728) :
    (main + reader + 61369 < 511909 →
      15473 + reader ≤ 466012 - main) ∧
    (main + reader + 61369 < 507906 →
      19476 + reader ≤ 466012 - main) ∧
    ((xs.map gain).sum = 0 → 466012 ≤ main) := by
  have h := gainIdentity xs
  omega

theorem requiredNewSignal (xs : List Extra) (main reader : Nat)
    (receipt : minimumCharge (xs.map Extra.old) = 62547020749018)
    (env : (xs.map expanded).sum ≤ main * 134217728) :
    (main + reader + 61369 < 511909 →
      2076699793626 + reader * 134217728 ≤ (xs.map gain).sum) ∧
    (main + reader + 61369 < 507906 →
      2613973358810 + reader * 134217728 ≤ (xs.map gain).sum) := by
  constructor
  · intro win
    have := necessaryGain xs main reader 511909 receipt env win
    omega
  · intro win
    have := necessaryGain xs main reader 507906 receipt env win
    omega

-- A file-by-file selector is not required to test this. A single
-- running sum of positive improvements can certify a rejection.
theorem reject511 (xs : List Extra) (main reader readerFloor : Nat)
    (receipt : minimumCharge (xs.map Extra.old) = 62547020749018)
    (env : (xs.map expanded).sum ≤ main * 134217728)
    (bound : readerFloor ≤ reader)
    (shortfall : (xs.map gain).sum < 2076699793626 + readerFloor * 134217728) :
    511909 ≤ main + reader + 61369 := by
  have h := (requiredNewSignal xs main reader receipt env).1
  omega

theorem reject507 (xs : List Extra) (main reader readerFloor : Nat)
    (receipt : minimumCharge (xs.map Extra.old) = 62547020749018)
    (env : (xs.map expanded).sum ≤ main * 134217728)
    (bound : readerFloor ≤ reader)
    (shortfall : (xs.map gain).sum < 2613973358810 + readerFloor * 134217728) :
    507906 ≤ main + reader + 61369 := by
  have h := (requiredNewSignal xs main reader receipt env).2
  omega

end MinArc.ChampionGates
