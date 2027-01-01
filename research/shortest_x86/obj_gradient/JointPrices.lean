import Simultaneous
namespace ObjJoint

-- Indices 0..31 are the complete two-rate cube. 32..44 are readout controls.
def prices : List Price := [
  ⟨492918, 15034⟩,
  ⟨492931, 15060⟩,
  ⟨492933, 15039⟩,
  ⟨492965, 15060⟩,
  ⟨492919, 15160⟩,
  ⟨492935, 15170⟩,
  ⟨492951, 15150⟩,
  ⟨493015, 15183⟩,
  ⟨492938, 15050⟩,
  ⟨492934, 15071⟩,
  ⟨492967, 15047⟩,
  ⟨492969, 15061⟩,
  ⟨492944, 15174⟩,
  ⟨492939, 15179⟩,
  ⟨492999, 15180⟩,
  ⟨493027, 15191⟩,
  ⟨492836, 15031⟩,
  ⟨492840, 15053⟩,
  ⟨492824, 15028⟩,
  ⟨492830, 15051⟩,
  ⟨492831, 15151⟩,
  ⟨492835, 15161⟩,
  ⟨492816, 15155⟩,
  ⟨492825, 15179⟩,
  ⟨492846, 15042⟩,
  ⟨492841, 15058⟩,
  ⟨492839, 15068⟩,
  ⟨492831, 15085⟩,
  ⟨492842, 15191⟩,
  ⟨492836, 15192⟩,
  ⟨492836, 15174⟩,
  ⟨492827, 15184⟩,
  ⟨492941, 14921⟩,
  ⟨492874, 14915⟩,
  ⟨492870, 14916⟩,
  ⟨492893, 14921⟩,
  ⟨492923, 14919⟩,
  ⟨492873, 14929⟩,
  ⟨492821, 14928⟩,
  ⟨492827, 14926⟩,
  ⟨492856, 14930⟩,
  ⟨492859, 14925⟩,
  ⟨492852, 14927⟩,
  ⟨492873, 14927⟩,
  ⟨492901, 14928⟩
]

def price (i : Nat) : Price := prices[i]?.getD base

set_option maxRecDepth 4096
set_option maxHeartbeats 2000000

theorem denseCertificate :
    prices.length = 45 ∧
    (price 18).total = 569221 ∧
    (price 22).main = 492816 ∧
    menu.all (fun p => decide (569221 ≤ (price p.key).total ∧
      492816 ≤ (price p.key).main)) = true := by decide

theorem everyPlan (p : Plan) :
    569221 ≤ (price p.key).total ∧ 492816 ≤ (price p.key).main := by
  exact of_decide_eq_true (List.all_eq_true.mp denseCertificate.2.2.2 p (exhaustive p))

theorem minimum :
    (price 38).total = 569118 ∧
    gap (price 38) = 9085 ∧
    (base :: prices).all (fun x => decide (569118 ≤ x.total)) = true := by decide

theorem simultaneousBills :
    (price 15).total = 569587 ∧ (price 31).total = 569380 ∧
    cross (fun i => gap (price i)) = -17 ∧
    cross (fun i => gap (price (16+i))) = -8 := by decide

end ObjJoint
