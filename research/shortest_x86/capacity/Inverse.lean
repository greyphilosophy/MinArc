import Std

namespace InverseRouter

variable {E : Type} (next : Bool → E → Bool) (loss : Bool → E → Nat)

def forward (s : Bool) : List E → Nat
  | [] => 0
  | e :: es => loss s e + forward (next s e) es

def backward (es : List E) : Bool → Nat :=
  es.foldr (fun e tail s => loss s e + tail (next s e)) (fun _ => 0)

theorem exactSuffix (es : List E) (s : Bool) :
    backward next loss es s = forward next loss s es := by
  induction es generalizing s with
  | nil => rfl
  | cons e es ih =>
    change loss s e + backward next loss es (next s e) = _
    rw [ih, forward]

theorem exclude (es : List E) (s : Bool) (budget : Nat)
    (h : budget < backward next loss es s) :
    ¬ forward next loss s es ≤ budget := by
  rw [exactSuffix] at h
  exact Nat.not_le_of_lt h

theorem collapse (s : Bool) (h : ∀ e, next s e = s) (es : List E) :
    forward next loss s es = (es.map (loss s)).sum := by
  induction es with
  | nil => rfl
  | cons e es ih => simp [forward, h, ih]

-- Conditional on measured streams and a packed-reader lower bound.
theorem noGain (main reader fixed : Nat)
    (hm : 493023 ≤ main) (hr : 14781 ≤ reader) (hf : 61369 ≤ fixed) :
    569173 ≤ main + reader + fixed := by omega

end InverseRouter

-- Sorted by (table, start), entries are (strict misses, replay bytes).
def InverseRouter.results4096 : List (Nat × Nat) :=
  [(6021197, 493023), (6021197, 493023), (6081436, 493268), (6081436, 493268), (6048126, 493074), (6048126, 493074), (5980292, 493316), (6244288, 493239), (6021197, 493023), (6170623, 493468), (6170623, 493468), (6119884, 493296), (6104696, 493259), (6176454, 493480), (6176454, 493480), (6021197, 493023), (6110177, 493301), (6114403, 493253), (6053957, 493086), (6053957, 493086), (6143144, 493286), (6143144, 493286), (6203383, 493532), (6203383, 493532), (6203383, 493532), (6203383, 493532)]

theorem InverseRouter.measured4096 :
    InverseRouter.results4096.length = 26 ∧
    InverseRouter.results4096.head? = some (6021197, 493023) ∧
    InverseRouter.results4096.all (fun r => 5980292 ≤ r.1 && 493023 ≤ r.2) = true := by decide

-- Sorted by (table, start), entries are (strict misses, replay bytes).
def InverseRouter.results22000 : List (Nat × Nat) :=
  [(6083977, 493023), (6083977, 493023), (6287903, 493253), (6287903, 493253), (6121591, 493095), (6121591, 493095), (6196105, 493295), (6430745, 493287), (6083977, 493023), (6497704, 493467), (6497704, 493467), (6320131, 493321), (6306719, 493261), (6505259, 493487), (6505259, 493487), (6083977, 493023), (6312665, 493320), (6314185, 493262), (6129146, 493115), (6129146, 493115), (6338947, 493330), (6338947, 493330), (6542873, 493560), (6542873, 493560), (6542873, 493560), (6542873, 493560)]

theorem InverseRouter.measured22000 :
    InverseRouter.results22000.length = 26 ∧
    InverseRouter.results22000.head? = some (6083977, 493023) ∧
    InverseRouter.results22000.all (fun r => 6083977 ≤ r.1 && 493023 ≤ r.2) = true := by decide
