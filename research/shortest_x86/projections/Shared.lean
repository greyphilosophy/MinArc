import Std
namespace Shared

abbrev Triple (α : Type) := Fin 3 → α

-- The shared path separates projection, gate dispatch and scaling.
def loop {α β γ δ : Type} (input : Triple α) (project : Triple (α → β))
    (gate : Triple (β → γ)) (scale : γ → δ) : Triple δ :=
  let z := fun i => project i (input i)
  fun i => scale (gate i (z i))

theorem unroll {α β γ δ : Type} (x : Triple α) (p : Triple (α → β))
    (g : Triple (β → γ)) (s : γ → δ) :
    loop x p g s = fun i => s (g i (p i (x i))) := rfl

theorem fanout {α β γ δ : Type} (x : α) (p : α → β)
    (g : Triple (β → γ)) (s : γ → δ) :
    loop (fun _ => x) (fun _ => p) g s =
      (let z := p x; fun i => s (g i z)) := rfl

theorem broadcast {α β γ δ : Type} (x : Triple α) (p : Triple (α → β))
    (g : β → γ) (s : γ → δ) :
    loop x p (fun _ => g) s = fun i => (s ∘ g) (p i (x i)) := rfl

-- Equal features preserve all later online state under the same decoded labels.
theorem replay {State Label Feature : Type} (step : State → Triple Feature → Label → State)
    (a b : State → Triple Feature) (same : ∀ s, a s = b s)
    (labels : List Label) (initial : State) :
    labels.foldl (fun s y => step s (a s) y) initial =
    labels.foldl (fun s y => step s (b s) y) initial := by
  rw [show a = b from funext same]

def cost (packed main : Nat) := 1001 + 85 + packed + main + 4573 + 37781 + 18275 - 4

theorem breakEven (packed : Nat) :
    cost packed 496381 < cost 13218 496391 ↔ packed ≤ 13227 := by
  unfold cost
  omega
end Shared

namespace Shared
def prices := [cost 13218 496391, cost 13283 496381, cost 13235 496380, cost 13238 496403, cost 13217 496391, cost 13249 496401]
def best := 571319
theorem minimum : best ∈ prices ∧ ∀ n ∈ prices, best ≤ n := by decide
end Shared
