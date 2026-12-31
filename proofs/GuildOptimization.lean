import proofs.GuildRecipes

/- Costs count the complete member, including the tag and program length.
   The outer frame and revision field have invariant widths. -/
namespace MinArc.Guild.Optimization

def member (ops payload : Nat) := 2 + ops + payload

theorem shorter (old new payload : Nat) (h : new ≤ old) :
    member new payload ≤ member old payload := by
  unfold member
  omega

def choose (old trial : Nat) := if trial < old then trial else old

theorem nonregression (incumbent : Nat) (offers : List Nat) :
    offers.foldl choose incumbent ≤ incumbent := by
  induction offers generalizing incumbent with
  | nil => exact Nat.le_refl _
  | cons a rest ih =>
    apply Nat.le_trans (ih (choose incumbent a))
    unfold choose
    split <;> omega

theorem preserve_archive (header frame : Nat) (incumbent offers : List Nat)
    (h : offers.length = incumbent.length)
    (wins : ∀ i (hi : i < offers.length) (hj : i < incumbent.length),
      offers[i] ≤ incumbent[i]) :
    header + offers.length * frame + offers.sum ≤
      header + incumbent.length * frame + incumbent.sum := by
  have sums : offers.sum ≤ incumbent.sum := by
    clear header frame
    induction offers generalizing incumbent with
    | nil => simp
    | cons a rest ih =>
      cases incumbent with
      | nil => simp at h
      | cons b tail =>
        simp only [List.length_cons, Nat.succ.injEq] at h
        have head : a ≤ b := wins 0 (by simp) (by simp)
        have tailLe := ih tail h (fun i hi hj => wins (i+1) (by simpa) (by simpa))
        simp only [List.sum_cons]
        exact Nat.add_le_add head tailLe
  rw [h]
  exact Nat.add_le_add_left sums _

-- In particular, three two-way shuffles and one eight-way shuffle
-- yield the same input to any fixed compressor on an 8192-byte block.
theorem plane_example (compress : Planes.Block → List UInt8) (x : Planes.Block) :
    member 1 (compress (Planes.run [.eight] x)).length + 2 =
      member 3 (compress (Planes.run [.two,.two,.two] x)).length := by
  rw [Planes.rewrite [.two,.two,.two] [.eight] (by decide)]
  unfold member
  omega

end MinArc.Guild.Optimization
