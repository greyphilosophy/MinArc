import Std

namespace Grid

abbrev Keys := List (List Nat)

def round1 : Keys :=
  [[0,0,0,0]] ++ (
    ([1,2]).flatMap fun w =>
    ([14,15,16,17]).flatMap fun s =>
    [[w,s,0,0]]) ++ (
    ([0,2]).flatMap fun w =>
    ([2,3,5,6]).flatMap fun n =>
    ([18,20,22,24]).flatMap fun r =>
    [[w,15,n,r]])

def round2 : Keys := [0,0,0] :: (
  ([6,14]).flatMap fun i =>
  ([2,3,4,6]).flatMap fun n =>
  ([10,12,14,16,18]).flatMap fun r =>
  [[i,n,r]])

def round3 : Keys :=
  (List.range 4).flatMap fun dir =>
  (List.range 3).flatMap fun mode =>
  ([13,12,14]).flatMap fun r =>
  [[dir,mode,r]]

def round4 : Keys := [0,0,0] :: (
  ([8,12,16]).flatMap fun height =>
  ([256,2048]).flatMap fun chain =>
  ([3,6]).flatMap fun unit =>
  [[height,chain,unit]])

def round5 : Keys := [14,6,12,0] :: (
  ([(1,10),(2,10),(3,14),(4,10),(7,18)]).flatMap fun ⟨mask,n⟩ =>
  ([14,16]).flatMap fun i =>
  ([11,12,13,14]).flatMap fun r =>
  [[i,n,r,mask]])

def round6 : Keys := [0,0,0,0] :: (
  ([8,16,22,28]).flatMap fun init =>
  ([22,26,30]).flatMap fun scale =>
  ([(4,5),(8,5),(16,5),(8,10),(16,10)]).flatMap fun ⟨m,cap⟩ =>
  [[init,scale,m,cap]])

def round7 : Keys := [0,0,0,0] :: (
  ([4,8,12]).flatMap fun depth =>
  ([1,2]).flatMap fun escape =>
  ([0,1]).flatMap fun update =>
  ([0,1]).flatMap fun delta =>
  [[depth,escape,update,delta]])

def round8 : Keys := [32,14,50,877] :: (
  ([20,24,28,32]).flatMap fun width =>
  ([9,14,20]).flatMap fun init =>
  ([25,50]).flatMap fun alpha =>
  ([500,750,1000,1300]).flatMap fun rate =>
  [[width,init,alpha,rate]])

def round9 : Keys := [0,0,0] :: (
  [1,4,16].flatMap fun d =>
  (if d=1 then [1,3,6] else [0,1,3,6]).flatMap fun s =>
  [11,12,13].flatMap fun r => [[d,s,r]])

def round10 : Keys := (List.range 25).map fun i => [i]

end Grid
