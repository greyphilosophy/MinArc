import Std

namespace MinArc.Reuse

-- Same sign test as the C++ update. Tie goes to the second rate.
def wins (bit : Bool) (delta : Int) : Bool :=
  if bit then decide (0 < delta) else decide (delta < 0)

def mass (d : Int) (bit : Bool) (p : Int) := if bit then p else d-p

theorem ranks (d p q : Int) (bit : Bool) :
    wins bit (p-q) = true ↔ mass d bit q < mass d bit p := by
  cases bit <;> simp [wins, mass] <;> omega

-- Exact numerator before class reweighting, steering denominator 256.
theorem reuseSteering (y p q t : Int) :
    256*(y-p)+t*(p-q) = 256*(y-q)-(256-t)*(p-q) := by
  simp only [Int.sub_mul, Int.mul_sub]
  omega

def step (s : Int) (win : Bool) : Int := if win then 128+s else 128-s

theorem bounded (s : Int) (low : -128 ≤ s) (high : s ≤ 128) (win : Bool) :
    0 ≤ step s win ∧ step s win ≤ 256 := by
  cases win <;> simp [step] <;> omega

theorem paired (s : Int) : step s true + step s false = 256 := by
  simp [step]
  omega

theorem breakEven (oldPacket oldReader packet reader : Nat) :
    packet + reader < oldPacket + oldReader ↔
      (packet : Int) - oldPacket < (oldReader : Int) - reader := by omega

end MinArc.Reuse

namespace MinArc.Reuse

-- Original coarse grid used eighths. The finer grid uses 128ths.
theorem sameRate (s : Int) (w : Bool) :
    step (16*s) w = 16*(if w then 8+s else 8-s) := by
  cases w <;> simp [step] <;> omega

end MinArc.Reuse

def residualMenu : List (Nat × Nat × Bool) :=
  [(252,0,false)] ++
  [16,32,64].flatMap (fun s => [(252,s,true),(252,s,false)]) ++
  [253,254,255].flatMap (fun t => [(t,0,false),(t,1,true)]) ++
  [(252,1,true),(248,3,false)]


-- Each item can include an expert index. No associativity assumption
-- on the vote operation: the fused traversal preserves addition order.
theorem MinArc.Reuse.fuse {Expert Prediction Votes : Type}
    (predict : Expert → Prediction) (vote : Votes → Prediction → Votes)
    (xs : List Expert) (v : Votes) :
    (xs.map predict).foldl vote v =
    xs.foldl (fun acc x => vote acc (predict x)) v := by
  induction xs generalizing v with
  | nil => rfl
  | cons x xs ih => exact ih (vote v (predict x))
