import Std
namespace MinArc.Diagnostics

-- All frozen heads assign the observed bit probability below half.
-- The odd Q15 numerator is (2 * p + 1) / 65536.
theorem universalFailure (best mix : Nat) (hi : mix ≤ best)
    (miss : best < 16384) : 2 * mix + 1 < 32768 := by omega

theorem severe (best : Nat) :
    best < 2048 ↔ 16 * (2 * best + 1) < 65536 := by omega

-- A router chooses from frozen observations before the next update.
def route {S X : Type} (choose : S → X → Fin 12) (s : S) (x : X)
    (heads : Fin 12 → Nat) := heads (choose s x)

theorem routingLimit {S X : Type} (choose : S → X → Fin 12) (s : S) (x : X)
    (heads : Fin 12 → Nat) (best : Nat) (bound : ∀ i, best ≤ heads i) :
    best ≤ route choose s x heads := bound _

-- Two outcome continuations of a shared prefix give the same current
-- choice for fixed causal inputs. Only the updated states may differ.
def step {S X : Type} (choose : S → X → Nat) (update : S → X → Bool → S)
    (s : S) (x : X) (y : Bool) := (choose s x, update s x y)

theorem beforeUpdate {S X : Type} (choose : S → X → Nat)
    (update : S → X → Bool → S) (s : S) (x : X) (a b : Bool) :
    (step choose update s x a).1 = (step choose update s x b).1 := rfl

theorem chargeLedger (base probe : List Nat) (gains harms : Nat)
    (ledger : probe.sum + gains = base.sum + harms) :
    probe.sum < base.sum ↔ harms < gains := by omega

-- New contexts have overlapping headroom. Never add savings as if disjoint.
theorem extra (old a b : Nat) :
    old - min old (min a b) = max (old-a) (old-b) := by omega

theorem breakEven (main packed : Nat) :
    main + packed + 61369 < 569139 ↔ main + packed ≤ 507769 := by omega

theorem pilot (packed : Nat) :
    492970 + packed + 61369 < 569139 ↔ packed ≤ 14799 := by omega
end MinArc.Diagnostics
