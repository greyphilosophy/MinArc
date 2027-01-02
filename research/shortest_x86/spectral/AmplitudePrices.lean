import Amplitude
import LocalPrices
namespace MinArc.Spectral.Hidden

def book1Amplitude : List Price := [
  ⟨84490, 1826, 7, 179485⟩,
  ⟨84490, 1826, 7, 179485⟩,
  ⟨84490, 1826, 7, 179485⟩,
  ⟨84490, 1826, 7, 179485⟩,
  ⟨84490, 1826, 7, 179485⟩,
  ⟨84489, 1826, 7, 179486⟩,
  ⟨84490, 1826, 7, 179485⟩]
def book1_gain : Price := ⟨84490, 1826, 7, 179485⟩
theorem book1_gain_min : book1_gain ∈ book1Amplitude ∧ total book1_gain = 265808 ∧
    (∀ x ∈ book1Amplitude, total book1_gain ≤ total x) := by
  exact ⟨by decide, rfl, (minimum book1_gain book1Amplitude (by decide)).2⟩
def book1_allGain : Price := ⟨80905, 1826, 0, 179485⟩
theorem book1_allGain_min : book1_allGain ∈ (book1 ++ book1Layers ++ book1Local ++ book1Amplitude) ∧ total book1_allGain = 262216 ∧
    (∀ x ∈ (book1 ++ book1Layers ++ book1Local ++ book1Amplitude), total book1_allGain ≤ total x) := by
  exact ⟨by decide, rfl, (minimum book1_allGain (book1 ++ book1Layers ++ book1Local ++ book1Amplitude) (by decide)).2⟩

def obj2Amplitude : List Price := [
  ⟨84490, 11, 7, 42820⟩,
  ⟨84490, 11, 7, 42820⟩,
  ⟨84491, 11, 7, 42819⟩,
  ⟨84491, 11, 7, 42819⟩,
  ⟨84491, 11, 7, 42819⟩,
  ⟨84491, 11, 7, 42819⟩,
  ⟨84491, 11, 7, 42819⟩]
def obj2_gain : Price := ⟨84491, 11, 7, 42819⟩
theorem obj2_gain_min : obj2_gain ∈ obj2Amplitude ∧ total obj2_gain = 127328 ∧
    (∀ x ∈ obj2Amplitude, total obj2_gain ≤ total x) := by
  exact ⟨by decide, rfl, (minimum obj2_gain obj2Amplitude (by decide)).2⟩
def obj2_allGain : Price := ⟨80905, 11, 0, 42820⟩
theorem obj2_allGain_min : obj2_allGain ∈ (obj2 ++ obj2Layers ++ obj2Local ++ obj2Amplitude) ∧ total obj2_allGain = 123736 ∧
    (∀ x ∈ (obj2 ++ obj2Layers ++ obj2Local ++ obj2Amplitude), total obj2_allGain ≤ total x) := by
  exact ⟨by decide, rfl, (minimum obj2_allGain (obj2 ++ obj2Layers ++ obj2Local ++ obj2Amplitude) (by decide)).2⟩

def picAmplitude : List Price := [
  ⟨84489, 11, 7, 18253⟩,
  ⟨84489, 11, 7, 18253⟩,
  ⟨84489, 11, 7, 18253⟩,
  ⟨84489, 11, 7, 18253⟩,
  ⟨84489, 11, 7, 18253⟩,
  ⟨84488, 11, 7, 18254⟩,
  ⟨84488, 11, 7, 18254⟩]
def pic_gain : Price := ⟨84489, 11, 7, 18253⟩
theorem pic_gain_min : pic_gain ∈ picAmplitude ∧ total pic_gain = 102760 ∧
    (∀ x ∈ picAmplitude, total pic_gain ≤ total x) := by
  exact ⟨by decide, rfl, (minimum pic_gain picAmplitude (by decide)).2⟩
def pic_allGain : Price := ⟨80904, 11, 0, 18253⟩
theorem pic_allGain_min : pic_allGain ∈ (pic ++ picLayers ++ picLocal ++ picAmplitude) ∧ total pic_allGain = 99168 ∧
    (∀ x ∈ (pic ++ picLayers ++ picLocal ++ picAmplitude), total pic_allGain ≤ total x) := by
  exact ⟨by decide, rfl, (minimum pic_allGain (pic ++ picLayers ++ picLocal ++ picAmplitude) (by decide)).2⟩

end MinArc.Spectral.Hidden
