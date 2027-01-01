import Std

namespace Preflight.Residual

def incumbentPrices : List Nat := [520706, 500347, 493924, 493078, 493037, 493025, 520508, 500116, 493866, 493074, 493035, 493024, 519946, 500028, 493869, 493077, 493035, 493023, 519770, 500011, 493873, 493073, 493032, 493023, 519890, 499981, 493877, 493070, 493031, 493023]
theorem incumbentGrid : incumbentPrices.length = 30 ∧
    493023 ∈ incumbentPrices ∧
    incumbentPrices.all (fun p => decide (493023 ≤ p)) = true := by decide
theorem incumbentCost (p extra : Nat) (hp : p ∈ incumbentPrices) :
    569173 + extra ≤ 61369 + 14781 + p + extra := by
  have h : 493023 ≤ p := of_decide_eq_true
    (List.all_eq_true.mp incumbentGrid.2.2 p hp)
  omega

def shared4096Prices : List Nat := [521279, 500869, 494439, 493589, 493546, 493534, 521061, 500649, 494383, 493584, 493544, 493533, 520450, 500560, 494385, 493586, 493545, 493533, 520309, 500552, 494392, 493582, 493542, 493533, 520419, 500520, 494394, 493578, 493541, 493532]
theorem shared4096Grid : shared4096Prices.length = 30 ∧
    493532 ∈ shared4096Prices ∧
    shared4096Prices.all (fun p => decide (493532 ≤ p)) = true := by decide
theorem shared4096Cost (p extra : Nat) (hp : p ∈ shared4096Prices) :
    569173 + extra ≤ 61369 + 14986 + p + extra := by
  have h : 493532 ≤ p := of_decide_eq_true
    (List.all_eq_true.mp shared4096Grid.2.2 p hp)
  omega

def shared22000Prices : List Nat := [521309, 500894, 494468, 493617, 493575, 493562, 521117, 500681, 494414, 493612, 493573, 493561, 520446, 500593, 494416, 493616, 493573, 493561, 520313, 500578, 494418, 493611, 493570, 493561, 520443, 500559, 494419, 493607, 493568, 493560]
theorem shared22000Grid : shared22000Prices.length = 30 ∧
    493560 ∈ shared22000Prices ∧
    shared22000Prices.all (fun p => decide (493560 ≤ p)) = true := by decide
theorem shared22000Cost (p extra : Nat) (hp : p ∈ shared22000Prices) :
    569173 + extra ≤ 61369 + 14951 + p + extra := by
  have h : 493560 ≤ p := of_decide_eq_true
    (List.all_eq_true.mp shared22000Grid.2.2 p hp)
  omega

end Preflight.Residual
