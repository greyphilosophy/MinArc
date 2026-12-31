import proofs.GuildPlanes
import proofs.GuildBytes
import proofs.GuildHistory
import proofs.GuildTables
import proofs.GuildPredictive

namespace MinArc.Guild.Recipes
open Planes History

abbrev Data := List UInt8

structure Recipe where
  enc : Data → Data
  dec : Data → Data
  exactRecovery : ∀ x, dec (enc x) = x

def thenDo (f g : Recipe) : Recipe where
  enc := g.enc ∘ f.enc
  dec := f.dec ∘ g.dec
  exactRecovery x := by simp only [Function.comp_apply, g.exactRecovery, f.exactRecovery]

infixl:65 " ▷ " => thenDo

def view (x : Data) : Block := fun i => x[i.val]?.getD 0

theorem view_ofFn (x : Block) : view (List.ofFn x) = x := by
  funext i
  have h : i.val < (List.ofFn x).length := by rw [List.length_ofFn]; exact i.isLt
  simp only [view, List.getElem?_eq_getElem h, List.getElem_ofFn, Option.getD_some]

theorem ofFn_view (x : Data) (h : x.length = 8192) : List.ofFn (view x) = x := by
  apply List.ext_getElem (by rw [List.length_ofFn, h])
  intro i h₁ h₂
  simp only [List.getElem_ofFn, view, List.getElem?_eq_getElem h₂, Option.getD_some]

-- The fallback outside the modeled width is the identity on both sides.
def shuffle (ops : List Op) : Recipe where
  enc x := if x.length = 8192 then List.ofFn (run ops (view x)) else x
  dec x := if x.length = 8192 then List.ofFn (view x ∘ power (13 - key ops)) else x
  exactRecovery x := by
    by_cases h : x.length = 8192
    · simp only [h, ↓reduceIte, List.length_ofFn, view_ofFn, undo, ofFn_view x h]
    · simp only [h, ↓reduceIte]

def delta : Recipe := ⟨V1.delta 0, V1.scan 0, fun x => V1.scan_delta x 0⟩

def stride : Recipe := ⟨History.trans (residual oldest) advance [0,0,0,0],
  restore (recover oldest) advance [0,0,0,0], stride4⟩

def half : Recipe where
  enc := List.map Bytes.halfTurn
  dec := List.map Bytes.halfTurn
  exactRecovery x := by
    have h : Bytes.halfTurn ∘ Bytes.halfTurn = id := funext fun b => (Bytes.permutations b).1
    rw [List.map_map, h, List.map_id]

def predict (f : UInt8 → UInt8) : Recipe :=
  ⟨blockResidual f, restore (recover (f ∘ oldest)) advance (List.replicate 256 0),
   block_recovery f⟩

def motion (rank unrank : UInt8 → UInt8 → UInt8)
    (ok : ∀ d x, unrank d (rank d x) = x) : Recipe :=
  ⟨History.trans rank (fun _ d => d) 0 ∘ V1.delta 0,
   V1.scan 0 ∘ restore unrank (fun _ d => d) 0, History.motion rank unrank ok⟩

-- The two initial orders reach the identical intermediate representation.
def front (ops : List Op) := shuffle ops ▷ stride ▷ shuffle [.four]

theorem shared (tail : Recipe) :
    (front [.four,.eight] ▷ tail).enc = (front [.eight,.four] ▷ tail).enc := by
  have h : (shuffle [.four,.eight]).enc = (shuffle [.eight,.four]).enc := by
    funext x
    simp only [shuffle, Planes.rewrite [.four,.eight] [.eight,.four] (by decide)]
  simp only [front, thenDo, h]

def middle := shuffle [.four,.four,.eight] ▷ delta ▷ delta

theorem smaller_chain (tail : Recipe) :
    (middle ▷ predict Tables.chain ▷ delta ▷ tail).enc =
    (middle ▷ predict Tables.sparse ▷ delta ▷ tail).enc := by
  simp only [thenDo, predict, Tables.collapse]

-- The terminal must independently supply a decoder and a round-trip proof.
def leaderboard (motionCodec zstd fields : Recipe) : List Recipe :=
  [front [.four,.eight] ▷ motionCodec ▷ zstd,
   middle ▷ predict Tables.sparse ▷ delta ▷ zstd,
   front [.eight,.four] ▷ motionCodec ▷ zstd,
   front [.eight,.four] ▷ delta ▷ delta ▷ zstd,
   front [.four,.eight] ▷ delta ▷ delta ▷ zstd,
   middle ▷ half ▷ delta ▷ zstd,
   middle ▷ delta ▷ zstd,
   front [.four,.eight] ▷ delta ▷ delta ▷ fields,
   middle ▷ fields]

end MinArc.Guild.Recipes
