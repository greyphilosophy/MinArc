import Envelope
import Fibonacci
namespace FibRoute

theorem bound (xs : List (Nat × Nat)) (bits : List Bool)
    (w paid bytes target : Nat)
    (cut : (target-1)*134217728 < best xs)
    (tr : QuantEnvelope.Transcript (2^24) w (bill xs bits) paid)
    (hw : 2^30 ≤ w) (pad : paid+2 ≤ bytes*8) : target ≤ bytes := by
  have h := Nat.le_trans (lower xs bits)
    (QuantEnvelope.transcriptBound _ _ _ _ bytes tr hw pad)
  omega
end FibRoute
