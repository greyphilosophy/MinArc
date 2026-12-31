import Init
namespace Parallel

-- Treat the rounded operations as opaque. No reassociation is required.
variable {F : Type}
abbrev Row (F : Type) := Nat → F

def delta (mul : F → F → F) (step : Bool → F) (scale feature : Row F)
    (bank : Bool) (k : Nat) := mul (mul (step bank) (scale k)) (feature k)

theorem shared (add mul : F → F → F) (step : Bool → F) (scale feature weights : Row F)
    (bank : Bool) (k : Nat) :
    add (weights k) (delta mul step scale feature bank k) =
    add (weights k) (mul (mul (step bank) (scale k)) (feature k)) := rfl

def lane (row : Row F) (block : Nat) (i : Fin 4) := row (4*block+i.val)

theorem packed (add : F → F → F) (a b : Row F) (block : Nat) (i : Fin 4) :
    lane (fun k => add (a k) (b k)) block i =
    add (lane a block i) (lane b block i) := rfl

theorem coverage (width k : Nat) (h : k < width) :
    (k < width / 4 * 4 ∧ 4*(k/4)+k%4 = k ∧ k%4 < 4) ∨
    (width / 4 * 4 ≤ k ∧ k < width) := by omega

theorem reserve (free n : Nat) (active : 0 < n) (ok : n ≤ (free-1024)/128) :
    1024 + 128*n ≤ free := by omega

theorem schedule {Key R : Type} (jobs : List Key) (f result : Key → R)
    (same : ∀ k, result k = f k) : jobs.map result = jobs.map f := by
  rw [funext same]
end Parallel
