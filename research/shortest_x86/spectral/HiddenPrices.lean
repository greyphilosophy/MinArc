import Hidden
import SpectralPrices
namespace MinArc.Spectral.Hidden

def book1Layers : List Price := [
  ⟨83861, 1826, 3, 179486⟩,
  ⟨83862, 1826, 3, 179485⟩,
  ⟨83859, 1826, 5, 179486⟩,
  ⟨83861, 1826, 3, 179486⟩,
  ⟨83859, 1826, 5, 179486⟩,
  ⟨83859, 1826, 5, 179486⟩,
  ⟨83856, 1826, 7, 179487⟩]
def book1_layers : Price := ⟨83861, 1826, 3, 179486⟩
theorem book1_layers_min : book1_layers ∈ book1Layers ∧ total book1_layers = 265176 ∧
    (∀ x ∈ book1Layers, total book1_layers ≤ total x) := by
  exact ⟨by decide, rfl, (minimum book1_layers book1Layers (by decide)).2⟩
def book1_combined : Price := ⟨80905, 1826, 0, 179485⟩
theorem book1_combined_min : book1_combined ∈ (book1 ++ book1Layers) ∧ total book1_combined = 262216 ∧
    (∀ x ∈ (book1 ++ book1Layers), total book1_combined ≤ total x) := by
  exact ⟨by decide, rfl, (minimum book1_combined (book1 ++ book1Layers) (by decide)).2⟩

def obj2Layers : List Price := [
  ⟨83863, 11, 3, 42819⟩,
  ⟨83863, 11, 3, 42819⟩,
  ⟨83861, 11, 5, 42819⟩,
  ⟨83863, 11, 3, 42819⟩,
  ⟨83862, 11, 5, 42818⟩,
  ⟨83861, 11, 5, 42819⟩,
  ⟨83860, 11, 7, 42818⟩]
def obj2_layers : Price := ⟨83863, 11, 3, 42819⟩
theorem obj2_layers_min : obj2_layers ∈ obj2Layers ∧ total obj2_layers = 126696 ∧
    (∀ x ∈ obj2Layers, total obj2_layers ≤ total x) := by
  exact ⟨by decide, rfl, (minimum obj2_layers obj2Layers (by decide)).2⟩
def obj2_combined : Price := ⟨80905, 11, 0, 42820⟩
theorem obj2_combined_min : obj2_combined ∈ (obj2 ++ obj2Layers) ∧ total obj2_combined = 123736 ∧
    (∀ x ∈ (obj2 ++ obj2Layers), total obj2_combined ≤ total x) := by
  exact ⟨by decide, rfl, (minimum obj2_combined (obj2 ++ obj2Layers) (by decide)).2⟩

def picLayers : List Price := [
  ⟨83861, 11, 3, 18253⟩,
  ⟨83861, 11, 3, 18253⟩,
  ⟨83859, 11, 5, 18253⟩,
  ⟨83861, 11, 3, 18253⟩,
  ⟨83859, 11, 5, 18253⟩,
  ⟨83859, 11, 5, 18253⟩,
  ⟨83857, 11, 7, 18253⟩]
def pic_layers : Price := ⟨83861, 11, 3, 18253⟩
theorem pic_layers_min : pic_layers ∈ picLayers ∧ total pic_layers = 102128 ∧
    (∀ x ∈ picLayers, total pic_layers ≤ total x) := by
  exact ⟨by decide, rfl, (minimum pic_layers picLayers (by decide)).2⟩
def pic_combined : Price := ⟨80904, 11, 0, 18253⟩
theorem pic_combined_min : pic_combined ∈ (pic ++ picLayers) ∧ total pic_combined = 99168 ∧
    (∀ x ∈ (pic ++ picLayers), total pic_combined ≤ total x) := by
  exact ⟨by decide, rfl, (minimum pic_combined (pic ++ picLayers) (by decide)).2⟩

end MinArc.Spectral.Hidden
