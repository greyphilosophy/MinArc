import Std

namespace JointPrefix

-- Keys address three successive 2048-row banks after the prefix bank.
def key (history shift bank bit : Nat) (share : Bool) :=
  256 + bank * 2048 + (history / 2^(bank*shift) % (if share then 128 else 256))*8 + bit

theorem addressSafe (h s b i : Nat) (hb : b < 3) (hi : i < 8) (share : Bool) :
    256 ≤ key h s b i share ∧ key h s b i share < 6400 := by
  unfold key
  cases share <;> simp <;> omega

theorem alias (x y b i : Nat) (same : x % 128 = y % 128) :
    256 + b*2048 + x%128*8 + i = 256 + b*2048 + y%128*8 + i := by rw [same]

-- Previously decoded bytes are the XOR predictors.
theorem invert (x prior : BitVec 8) : (x ^^^ prior) ^^^ prior = x := by bv_decide

theorem route (xs : List UInt8) (cut : Nat) :
    xs.take cut ++ xs.drop cut = xs := List.take_append_drop cut xs

-- The selected rate and cap are a single policy. Both clients make the
-- same update from identical prior state and decoded observations.
structure Rule where
  rates : Fin 4 → Nat
  decay : Nat

def rule (alt : Bool) : Rule :=
  if alt then ⟨fun i => [50,175,150,140][i.val]!,6⟩ else ⟨fun i => [60,200,125,124][i.val]!,4⟩

def train {S X : Type} (step : Rule → S → X → S) (alt : Bool) (s : S) (xs : List X) :=
  xs.foldl (step (rule alt)) s

theorem sharedUpdate {S X : Type} (step : Rule → S → X → S) (alt : Bool)
    (s : S) (a b : List X) :
    train step alt s (a ++ b) = train step alt (train step alt s a) b := by
  simp [train,List.foldl_append]

structure Row where
  id : Nat
  loader : Nat
  packed : Nat
  tail : Nat
  total : Nat
  deriving DecidableEq

def check (rows : List Row) (winner : Row) : Bool :=
  rows.map Row.id == List.range 76 &&
  rows.contains winner &&
  rows.all (fun r => decide (r.total = r.loader+r.packed+r.tail ∧ winner.total ≤ r.total))

theorem minimum (rows : List Row) (w : Row) (h : check rows w = true) :
    rows.map Row.id = List.range 76 ∧ w ∈ rows ∧
    ∀ r ∈ rows, r.total = r.loader+r.packed+r.tail ∧ w.total ≤ r.total := by
  simpa [check,List.all_eq_true,and_assoc] using h

-- Exclusion needs a common contract. A different contract is inconclusive.
theorem excluded (rows : List Row) (w : Row) (limit : Nat)
    (ok : check rows w = true) (over : limit < w.total) :
    ¬ ∃ r ∈ rows, r.total ≤ limit := by
  rintro ⟨r,mem,le⟩
  exact (Nat.not_le_of_lt over) (Nat.le_trans ((minimum rows w ok).2.2 r mem).2 le)

theorem inclusion {P O : Type} (decode : P → O) (cost : P → Nat)
    (target : O) (budget : Nat) (p : P) (same : decode p = target)
    (fits : cost p ≤ budget) : ∃ q, decode q = target ∧ cost q ≤ budget :=
  ⟨p,same,fits⟩

end JointPrefix

namespace JointPrefix
def grammar : List (Nat × Bool × Nat × Nat × Int × Nat) :=
  let salt := 11400714819323198485
  let grid := [8,4,12].flatMap fun s =>
    [false,true].flatMap fun share =>
    [0,1,25].flatMap fun stride =>
    [0,1].map fun p => (s,share,stride,p,(0 : Int),salt)
  let boundary := ([0,-8,-32,8,32,128] : List Int).flatMap fun cut =>
    [0,1].map fun p => (8,false,0,p,cut,salt)
  let address := (List.range 12).map fun i => (8,false,0,0,(0 : Int),salt+2*i)
  let shared := (List.range 8).flatMap fun i =>
    [0,1].map fun p => (8,false,0,p,(0 : Int),salt+2*i)
  grid ++ boundary ++ address ++ shared

theorem count : grammar.length = 76 := by decide

-- A decoder consuming the same inner image has the same result under
-- the same deterministic launch contract.
theorem transfer {I O : Type} (decode : I → O) (a b : I) (target : O)
    (eq : a = b) (replay : decode b = target) : decode a = target := by
  rw [eq,replay]
end JointPrefix

namespace JointPrefix

-- Distinguish the four phases even when a control occurs in several.
def templates := grammar.zip ((List.replicate 36 0) ++ List.replicate 12 1 ++
  List.replicate 12 2 ++ List.replicate 16 3 : List Nat)

theorem rowSplice (recent prior : BitVec 64) :
    ((recent <<< 40) >>> 40 ||| (prior <<< 24)) =
    ((recent &&& 0xffffff) ||| (prior <<< 24)) := by bv_decide

theorem foldHigh (x : Nat) : (x + 128) % 128 = x % 128 := by omega

end JointPrefix

namespace JointPrefix
-- The prefix key uses the first store and skips the history advance.
def stores (base : Nat) (keys : List Nat) := keys.map (fun i => base + i*128)
theorem factorStore (base c : Nat) (ks : List Nat) :
    (base + c*128) :: stores base ks = stores base (c::ks) := rfl

theorem finalist (rows : List Row) (w f : Row) (ok : check rows w = true)
    (improves : f.total ≤ w.total) :
    f ∈ f::rows ∧ ∀ r ∈ f::rows, f.total ≤ r.total := by
  refine ⟨by simp, ?_⟩
  intro r h
  rcases List.mem_cons.mp h with h | h
  · exact h ▸ Nat.le_refl _
  · exact Nat.le_trans improves ((minimum rows w ok).2.2 r h).2
end JointPrefix
