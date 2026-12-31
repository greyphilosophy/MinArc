import Init

namespace IndependentPrediction

-- The split used by the 32-bit coder, before common-byte removal.
def split (l h p : Nat) := l + ((h-l)/4096)*(4096-p)

theorem partitions {l h p : Nat} (nonempty : l < h) (positive : 0 < p) :
    l ≤ split l h p ∧ split l h p < h := by
  unfold split
  constructor
  · omega
  have le := Nat.mul_le_mul_left ((h-l)/4096) (show 4096-p ≤ 4095 by omega)
  omega

def admits (l h p code : Nat) (y : Bool) :=
  if y then split l h p < code ∧ code ≤ h else l ≤ code ∧ code ≤ split l h p

theorem recover {l h p code : Nat} {y : Bool} (e : admits l h p code y) :
    decide (split l h p < code) = y := by
  cases y <;> simp [admits] at * <;> omega

theorem removeByte (lo hi code digit : Nat) (a : lo ≤ code) (b : code ≤ hi)
    (d : digit < 256) :
    256*lo ≤ 256*code+digit ∧ 256*code+digit ≤ 256*hi+255 := by omega

-- One addressed counter pair. Aliases share an update in the same order.
abbrev Counts := Bool → Nat
def observe (c : Counts) (y b : Bool) : Nat :=
  if b = y then min 255 (c b + 1) else if c b > 5 then 4 + c b / 4 else c b

theorem bounded (c : Counts) (h : ∀ b, c b ≤ 255) (y b : Bool) :
    observe c y b ≤ 255 := by
  have := h b
  unfold observe
  split
  · omega
  · split <;> omega

def update {α : Type} (bank : Nat → α) (key : Nat) (f : α → α) (i : Nat) :=
  if i = key then f (bank i) else bank i

theorem reuse {α : Type} (bank : Nat → α) (key : Nat) (f : α → α) :
    update bank key f key = f (bank key) ∧
    ∀ j, j ≠ key → update bank key f j = bank j := by
  simp [update]
  intro j h
  simp [h]

-- A decoded bit updates each shared predictor by a clipped integer gradient.
def learn (w x error divisor : Int) :=
  max (-32767) (min 32767 (w + (x*error).tdiv divisor))

theorem stable (w x e d : Int) :
    -32767 ≤ learn w x e d ∧ learn w x e d ≤ 32767 := by
  unfold learn
  omega

-- Models and any context collisions stay in sync after the same bit decisions.
def trace {S : Type} (next : S → Bool → S) (forecast : S → Nat) (s : S) :
    List Bool → List Nat
  | [] => []
  | b::bs => forecast s :: trace next forecast (next s b) bs

theorem causal {S : Type} (next : S → Bool → S) (forecast : S → Nat)
    (s : S) (pre tail : List Bool) :
    trace next forecast s (pre ++ tail) =
      trace next forecast s pre ++ trace next forecast (pre.foldl next s) tail := by
  induction pre generalizing s with
  | nil => simp [trace]
  | cons b bs ih => simp [trace, ih]

-- Compose an exact arithmetic reader with any exact target grammar.
theorem compose {A B C : Type} (packet : A → B) (restore : B → A)
    (encode : B → C) (decode : C → B) (x : A)
    (g : restore (packet x) = x) (r : decode (encode (packet x)) = packet x) :
    restore (decode (encode (packet x))) = x := by rw [r,g]

-- A transcript records the current interval and the code at each step.
-- The hypotheses concern the actual packets, not an unverified decoder oracle.
structure Step where
  lo : Nat
  hi : Nat
  code : Nat

def readBits {S : Type} (next : S → Bool → S) (f : S → Nat) (s : S) :
    List Step → List Bool
  | [] => []
  | r::rs =>
    let b := decide (split r.lo r.hi (f s) < r.code)
    b :: readBits next f (next s b) rs

inductive Valid {S : Type} (next : S → Bool → S) (f : S → Nat) :
    S → List Step → List Bool → Prop where
  | nil (s) : Valid next f s [] []
  | cons {s} {r : Step} {rs b bs} : admits r.lo r.hi (f s) r.code b →
      Valid next f (next s b) rs bs → Valid next f s (r::rs) (b::bs)

theorem roundTrip {S : Type} {next : S → Bool → S} {f : S → Nat}
    {s : S} {rs : List Step} {bs : List Bool} (h : Valid next f s rs bs) :
    readBits next f s rs = bs := by
  induction h with
  | nil => rfl
  | cons ok _ ih => simp [readBits, recover ok, ih]

end IndependentPrediction
