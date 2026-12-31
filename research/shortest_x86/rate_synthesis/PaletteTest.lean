import Palette

-- The Cartesian menu for three slots contains assignments using three
-- distinct rates. The constrained optimizer can use only two.
example : Palette.Optimal [16,0,-16] 1 0 12 [0,12,12] := by
  apply Palette.checked
  native_decide

-- The checker rejects a globally suboptimal but locally assigned pair.
example : Palette.check [16,0,-16] 1 0 16 [0,0,16] = false := by native_decide
-- A lower rate wins an exact tie. Only one rate need be used.
example : Palette.Optimal [2,2,2] 2 7 8 [7,7,7] := by
  apply Palette.checked
  native_decide
example : Palette.check [2,2,2] 2 7 8 [8,8,8] = false := by native_decide
example : Palette.Optimal [0] 1 8 8 [8] := by apply Palette.checked; native_decide
example : Palette.Optimal [] 1 0 0 [] := by apply Palette.checked; native_decide
example : Palette.check [1] 1 8 8 [] = false := by native_decide
#print axioms Palette.covers
#print axioms Palette.checked
