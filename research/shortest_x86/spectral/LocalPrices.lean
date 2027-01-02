import Local
import HiddenPrices
namespace MinArc.Spectral.Hidden

def book1Local : List Price := [
  ⟨83922, 1826, 7, 179485⟩,
  ⟨83922, 1826, 7, 179485⟩,
  ⟨83921, 1826, 7, 179486⟩,
  ⟨83922, 1826, 7, 179485⟩,
  ⟨83921, 1826, 7, 179486⟩,
  ⟨83922, 1826, 7, 179485⟩,
  ⟨83921, 1826, 7, 179486⟩]
def book1Multi : List Price := [
  ⟨83921, 1826, 7, 179486⟩,
  ⟨83921, 1826, 7, 179486⟩,
  ⟨83922, 1826, 7, 179485⟩,
  ⟨83921, 1826, 7, 179486⟩]
def book1_local : Price := ⟨83922, 1826, 7, 179485⟩
theorem book1_local_min : book1_local ∈ book1Local ∧ total book1_local = 265240 ∧
    (∀ x ∈ book1Local, total book1_local ≤ total x) := by
  exact ⟨by decide, rfl, (minimum book1_local book1Local (by decide)).2⟩
def book1_multi : Price := ⟨83922, 1826, 7, 179485⟩
theorem book1_multi_min : book1_multi ∈ book1Multi ∧ total book1_multi = 265240 ∧
    (∀ x ∈ book1Multi, total book1_multi ≤ total x) := by
  exact ⟨by decide, rfl, (minimum book1_multi book1Multi (by decide)).2⟩
def book1_union : Price := ⟨80905, 1826, 0, 179485⟩
theorem book1_union_min : book1_union ∈ (book1 ++ book1Layers ++ book1Local) ∧ total book1_union = 262216 ∧
    (∀ x ∈ (book1 ++ book1Layers ++ book1Local), total book1_union ≤ total x) := by
  exact ⟨by decide, rfl, (minimum book1_union (book1 ++ book1Layers ++ book1Local) (by decide)).2⟩

def obj2Local : List Price := [
  ⟨83923, 11, 7, 42819⟩,
  ⟨83923, 11, 7, 42819⟩,
  ⟨83923, 11, 7, 42819⟩,
  ⟨83923, 11, 7, 42819⟩,
  ⟨83923, 11, 7, 42819⟩,
  ⟨83923, 11, 7, 42819⟩,
  ⟨83923, 11, 7, 42819⟩]
def obj2Multi : List Price := [
  ⟨83923, 11, 7, 42819⟩,
  ⟨83923, 11, 7, 42819⟩,
  ⟨83923, 11, 7, 42819⟩,
  ⟨83923, 11, 7, 42819⟩]
def obj2_local : Price := ⟨83923, 11, 7, 42819⟩
theorem obj2_local_min : obj2_local ∈ obj2Local ∧ total obj2_local = 126760 ∧
    (∀ x ∈ obj2Local, total obj2_local ≤ total x) := by
  exact ⟨by decide, rfl, (minimum obj2_local obj2Local (by decide)).2⟩
def obj2_multi : Price := ⟨83923, 11, 7, 42819⟩
theorem obj2_multi_min : obj2_multi ∈ obj2Multi ∧ total obj2_multi = 126760 ∧
    (∀ x ∈ obj2Multi, total obj2_multi ≤ total x) := by
  exact ⟨by decide, rfl, (minimum obj2_multi obj2Multi (by decide)).2⟩
def obj2_union : Price := ⟨80905, 11, 0, 42820⟩
theorem obj2_union_min : obj2_union ∈ (obj2 ++ obj2Layers ++ obj2Local) ∧ total obj2_union = 123736 ∧
    (∀ x ∈ (obj2 ++ obj2Layers ++ obj2Local), total obj2_union ≤ total x) := by
  exact ⟨by decide, rfl, (minimum obj2_union (obj2 ++ obj2Layers ++ obj2Local) (by decide)).2⟩

def picLocal : List Price := [
  ⟨83921, 11, 7, 18253⟩,
  ⟨83921, 11, 7, 18253⟩,
  ⟨83921, 11, 7, 18253⟩,
  ⟨83920, 11, 7, 18254⟩,
  ⟨83921, 11, 7, 18253⟩,
  ⟨83921, 11, 7, 18253⟩,
  ⟨83921, 11, 7, 18253⟩]
def picMulti : List Price := [
  ⟨83921, 11, 7, 18253⟩,
  ⟨83921, 11, 7, 18253⟩,
  ⟨83921, 11, 7, 18253⟩,
  ⟨83921, 11, 7, 18253⟩]
def pic_local : Price := ⟨83921, 11, 7, 18253⟩
theorem pic_local_min : pic_local ∈ picLocal ∧ total pic_local = 102192 ∧
    (∀ x ∈ picLocal, total pic_local ≤ total x) := by
  exact ⟨by decide, rfl, (minimum pic_local picLocal (by decide)).2⟩
def pic_multi : Price := ⟨83921, 11, 7, 18253⟩
theorem pic_multi_min : pic_multi ∈ picMulti ∧ total pic_multi = 102192 ∧
    (∀ x ∈ picMulti, total pic_multi ≤ total x) := by
  exact ⟨by decide, rfl, (minimum pic_multi picMulti (by decide)).2⟩
def pic_union : Price := ⟨80904, 11, 0, 18253⟩
theorem pic_union_min : pic_union ∈ (pic ++ picLayers ++ picLocal) ∧ total pic_union = 99168 ∧
    (∀ x ∈ (pic ++ picLayers ++ picLocal), total pic_union ≤ total x) := by
  exact ⟨by decide, rfl, (minimum pic_union (pic ++ picLayers ++ picLocal) (by decide)).2⟩

end MinArc.Spectral.Hidden
