import Std
namespace Distill
-- Finite pricing receipts in alphabetical order of build directory.
def linked : List Nat := [571460, 571379, 572639, 571542, 571545, 571525, 571562, 571515, 571560, 571737, 571547, 571515, 571598, 571601, 571358, 571427, 571532]
def loader : List Nat := [571358, 571357, 571356, 571355, 571354, 571356, 571355, 571354, 571353, 571352, 571355, 571354, 571353, 571352, 571351, 571357, 571356, 571355, 571354, 571353, 571355, 571354, 571353, 571352, 571351, 571354, 571353, 571352, 571351, 571350]
def discounted (j : Nat) : Bool := (15387 / 2^j) % 2 == 1

theorem mask : (List.range 16).filter discounted = [0,1,3,4,10,11,12,13] := by decide

theorem measured : linked.length = 17 ∧ 571358 ∈ linked ∧
    linked.foldl min 571545 = 571358 ∧
    loader.length = 30 ∧ 571350 ∈ loader ∧
    loader.foldl min 571358 = 571350 ∧
    1098 + 13209 + 496418 + 4573 + 37781 + 18275 - 4 = 571350 ∧
    571537 = 571350 + 187 ∧ 571350 - 570999 = 351 := by decide
end Distill
