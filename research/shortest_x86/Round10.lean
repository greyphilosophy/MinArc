import Std

namespace Layout

def packet (geo main side pic : List UInt8) := geo ++ main ++ side ++ pic

theorem length (geo main side pic : List UInt8) (h : side.length=5702) :
    (packet geo main side pic).length =
      geo.length + main.length + 5702 + pic.length := by
  simp [packet,h,Nat.add_assoc]

theorem fixed (x a b : Nat) : a + x ≤ b + x ↔ a ≤ b := by omega

theorem recover (p : List UInt8) (n m s : Nat) :
    p.take n ++ (p.drop n).take m ++ ((p.drop n).drop m).take s ++
    (((p.drop n).drop m).drop s) = p := by
  simp only [List.append_assoc, List.take_append_drop]

end Layout
