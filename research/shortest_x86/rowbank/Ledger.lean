import Learning
open DerivativeMixer

def measured : List (Nat × Nat) := [(496311, 13251), (496311, 13236), (496270, 13334), (496270, 13303), (496262, 13335), (496262, 13305), (496256, 13336), (496256, 13305), (496315, 13334), (496315, 13308), (496317, 13335), (496317, 13308), (496309, 13323), (496309, 13303)]
def price (p : Nat × Nat) := 1080 + 37781 + 4573 + 18249 + p.1 + p.2

theorem minimum : measured.length = 14 ∧
    choose (measured.map price) 571230 = 571230 ∧
    571230 ∈ measured.map price := by decide +kernel

theorem sevenMinimum :
    let prices := (measured.drop 2).map price
    prices.length = 12 ∧ 571244 ∈ prices ∧
    (∀ n ∈ prices, 571244 ≤ n) := by decide +kernel
