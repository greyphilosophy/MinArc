import Init

namespace FourRegion

def charged (n : Nat) (xs : List Nat) := xs.map fun x => 61369 + n + x
def plain := charged 493728 [14506, 14505, 14512, 14506, 14502, 14501, 14499, 14505, 14500, 14503, 14497, 14504, 14500, 14503, 14497, 14506, 14503, 14504, 14514, 14592, 14473, 14497, 14533, 14602, 14673, 14445, 14516, 14454, 14529, 14538, 14490, 14530, 14578, 14516, 14442, 14565]
def trimmed := charged 493728 [14098, 14086, 14093, 14077, 14099, 14088, 14090, 14077, 14097, 14091, 14084, 14081, 14092, 14081, 14073, 14070]
def control := charged 493761 [14056, 14041, 14028, 14018]

def minimum (v : Nat) (xs : List Nat) := v ∈ xs ∧ ∀ x ∈ xs, v ≤ x

theorem prices : minimum 569539 plain ∧ minimum 569167 (plain ++ trimmed) ∧
    minimum 569148 control ∧ minimum 569148 (plain ++ trimmed ++ control) := by
  unfold minimum
  decide

theorem target : plain.head? = some 569603 ∧ 569167 + 436 = 569603 ∧
    569167 + 25 ≤ 569603 ∧ 569148 + 19 = 569167 := by decide

end FourRegion
