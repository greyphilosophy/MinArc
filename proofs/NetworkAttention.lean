import proofs.NetworkMachine

/-! Derived constructs lowered to the charged network syntax.
Attention here is hard selection, with a stable first maximum.
-/
namespace MinArc.Network.Attention
open Term

abbrev Entry := Term × Term

def sample (s : Vec) (a : Entry) := (a.1.run s, a.2.run s)

-- The winner keeps both key score and value, so later stages can
-- specialize a prediction based on match quality.
def better (a b : Entry) : Entry :=
  let d := pair .sub b.1 a.1
  let takeB := pair .sub (relu d) (relu (pair .sub d (lit 1)))
  (pair .add a.1 (relu d), mux takeB a.2 b.2)

theorem compareExact (s : Vec) (a b : Entry) :
    sample s (better a b) =
      if a.1.run s < b.1.run s then sample s b else sample s a := by
  simp only [sample, better, mux, Term.run, Op.apply]
  split
  · rw [show max 0 (b.1.run s - a.1.run s) -
        max 0 (b.1.run s - a.1.run s - 1) = 1 by omega]
    simp; omega
  · rw [show max 0 (b.1.run s - a.1.run s) = 0 by omega,
        show max 0 (b.1.run s - a.1.run s - 1) = 0 by omega]
    simp

def attend (first : Entry) (rest : List Entry) := rest.foldl better first

theorem maximum (s : Vec) (first : Entry) (rest : List Entry) :
    sample s (attend first rest) ∈ (first :: rest).map (sample s) ∧
    ∀ e ∈ first :: rest, (sample s e).1 ≤ (sample s (attend first rest)).1 := by
  induction rest generalizing first with
  | nil => simp [attend]
  | cons a xs ih =>
    change sample s (attend (better first a) xs) ∈ _ ∧
      ∀ e ∈ first :: a :: xs, (sample s e).1 ≤ (sample s (attend (better first a) xs)).1
    obtain ⟨mem,bound⟩ := ih (better first a)
    have h := bound _ (List.mem_cons_self ..)
    rw [List.map_cons, List.mem_cons, compareExact] at mem
    rw [compareExact] at h
    simp only [List.map_cons, List.mem_cons]
    constructor
    · rcases mem with eq | tail
      · rw [eq]; split <;> simp
      · exact .inr (.inr tail)
    · intro e he
      rcases he with rfl | rfl | tail
      · simp only [sample] at h ⊢; split at h <;> omega
      · simp only [sample] at h ⊢; split at h <;> omega
      · exact bound e (List.mem_cons_of_mem _ tail)

-- Each head may have its own query and read a shared key/value bank.
def keys (query : Term) (positions : List (Nat × Nat)) : List Entry :=
  positions.map fun kv => (pair .mul query (slot kv.1), slot kv.2)

-- Read and write a learned, decoder-visible dictionary with a dynamic
-- index. Addresses outside the bank return zero and leave rows unchanged.
def fetch (key : Term) (base count : Nat) :=
  Micro.select key count (fun i => slot (base + i.val))

theorem fetchHit (s : Vec) (key : Term) (base count : Nat) (i : Fin count)
    (h : key.run s = i.val) :
    (fetch key base count).run s = (slot (base + i.val)).run s := by
  unfold fetch
  rw [Micro.dispatch, lookup _ _ _ _ i.val h, dif_pos i.isLt]

def writeRow (key value : Term) (base i : Nat) :=
  mux (indicator key i) (slot (base+i)) value

theorem isolated (s : Vec) (key value : Term) (base i : Nat) :
    (writeRow key value base i).run s =
      if key.run s = i then value.run s else (slot (base+i)).run s := by
  simp only [writeRow, mux, Term.run, exactIndicator, Op.apply]
  split <;> simp <;> omega

def writeBank (key value : Term) (base count : Nat) :=
  (List.range count).map (writeRow key value base)

-- Train the addressed row from the current bit using the previous bit
-- as key. During learning, slot 0 is y, slot 1 the old key, then rows.
def memory : Net :=
  ⟨[], [], fetch (slot 0) 1 2, slot 0 :: writeBank (slot 1) (slot 0) 2 2⟩

example : update memory [1,7,9] false = [0,7,0] := by decide
example : predict memory (update memory [1,7,9] false) = 7 := by decide
example : sample [2,3,17,3,19]
    (attend (lit (-1),lit 0) (keys (slot 0) [(1,2),(3,4)])) = (6,17) := by decide

end MinArc.Network.Attention
