import proofs.Insufficiency
import proofs.SetCertificatesTests
open MinArc.Insufficiency MinArc.TransformBytes MinArc.SetCertificates
open CalgarySets

#print axioms primitive
#print axioms composition
#print axioms recursion
#print axioms shared
#print axioms sharedPayload
#print axioms description
#print axioms separation
#print axioms external
#print axioms fixedSuffix

-- A distinguishing pair of two-row inputs. Exchanging two complete
-- rows is already impossible for a fixed causal program.
def swapRows (x : Bytes) := x.drop 216 ++ x.take 216
example : ¬ ∃ p : List Op, ∀ z, run p z = swapRows z :=
  primitive swapRows (List.replicate 432 0)
    (List.replicate 216 0 ++ List.replicate 216 1) 1
    (by native_decide) (by native_decide)

-- Enumerate every path with at most two records over the measured menu.
def shallow : List Nat := menu.flatMap fun e =>
  if e.src != 0 then []
  else if e.dst == 24 then [e.cost+2]
  else (menu.filter fun f => f.src == e.dst && f.dst == 24).map fun f => e.cost+f.cost+2

theorem shallowPrice : Beats shallow 72 :=
  (sound ..).mp (by native_decide)

example : shallow.length = 9 ∧ shallow.contains 73 = true := by native_decide
example : cost (.split (.leaf 36) (.split (.leaf 4) (.leaf 30))) + 2 = 72 := rfl
example : 3*(6+7) + 8+6 + 260+5+224 = 542 := by decide
example : 2+(542+7)/8 = 70 ∧ 70 < 72 := by decide

-- At least this many suffix bytes must change or be removed to hit the
-- external price, even if all the other fields become free.
example (keep spare : Nat) (h : keep + spare ≤ 511909) :
    111079 ≤ 622988 - keep := by omega

-- Measured prices, conditional on the byte comparisons in the audit.
-- MFD1 + stream header + mode + frame = 232. A reversed region also
-- pays one file index and a two-byte row width.
example : Beats [623084+232] (622701+235) := (sound ..).mp (by decide)
example : Beats [623316,622936,620376] 620140 :=
  (composition ..).mpr (by decide)
example : 631136 - 630995 = 141 := by decide
example : 639253 + 14*40 - (623084 + 40) = 16689 := by decide
example : 623084+40 < 639253 + 14*40 :=
  sharedPayload _ _ (by decide) 40 14 (by decide)
