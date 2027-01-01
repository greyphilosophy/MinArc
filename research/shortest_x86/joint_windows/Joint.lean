import Envelope
namespace Joint
set_option maxRecDepth 8192
set_option maxHeartbeats 8000000

structure Choice where
  a : Fin 4
  b : Fin 4
  c : Fin 4
  d : Fin 4
  e : Fin 4
  deriving DecidableEq

def index (x : Choice) : Fin 1024 :=
  ⟨x.a.val+4*x.b.val+16*x.c.val+64*x.d.val+256*x.e.val,by omega⟩

def digit (n : Nat) : Fin 4 := ⟨n%4, Nat.mod_lt _ (by decide)⟩
def decode (k : Fin 1024) : Choice :=
  ⟨digit k.val,digit (k.val/4),digit (k.val/16),digit (k.val/64),digit (k.val/256)⟩

theorem complete (k : Fin 1024) : index (decode k) = k := by
  apply Fin.ext
  simp only [index,decode,digit]
  omega

theorem roundTrip (x : Choice) : decode (index x) = x := by
  cases x
  simp only [decode,index,digit,Choice.mk.injEq,Fin.ext_iff]
  omega

def lengths (x : Choice) : List Nat :=
  [#[8,16,32,64][x.a.val]!, #[128,256,512,1024][x.b.val]!,
   #[1536,2048,4096,8192][x.c.val]!, #[12288,16384,32768,65536][x.d.val]!,
   #[131072,196608,233472,327680][x.e.val]!]

-- Last 22 bits store payload length. The other ten encode all five spans.
theorem header (x : Choice) (n : Nat) (fits : n < 2^22) :
    let w := (index x).val * 2^22 + n
    w < 2^32 ∧ w % 2^22 = n ∧ w / 2^22 = (index x).val := by
  have := (index x).isLt
  dsimp
  omega

-- A vote uses only events strictly before this decision. Implied bits
-- are zero increments. The two forecasts are independent of the route.
def window (past : List Int) (length : Nat) := (past.take length).sum

theorem rolling (past : List Int) (newest old : Int) (n : Nat)
    (leaves : window past (n+1) = window past n + old) :
    window (newest::past) (n+1) = window past (n+1) + newest - old := by
  have h : window (newest::past) (n+1) = newest + window past n := by
    simp [window]
  omega

-- A 20-bit signature records all candidate votes. A projection sends
-- each signature to its chosen five bits, combining charges by addition.
structure Cell where
  key : Nat
  a : Nat
  b : Nat

def cost (m : Fin (2^32)) (x : Cell) := if m.val.testBit x.key then x.b else x.a
def total (xs : List Cell) (m : Fin (2^32)) := (xs.map (cost m)).sum
def oracle (xs : List Cell) := (xs.map fun x => min x.a x.b).sum

theorem merge (m : Fin (2^32)) (k a b c d : Nat) :
    cost m ⟨k,a+c,b+d⟩ = cost m ⟨k,a,b⟩ + cost m ⟨k,c,d⟩ := by
  simp only [cost]
  split <;> rfl

theorem relax (xs : List Cell) (m : Fin (2^32)) : oracle xs ≤ total xs m := by
  induction xs with
  | nil => simp [oracle,total]
  | cons x xs ih =>
    simp only [oracle,total,List.map_cons,List.sum_cons] at *
    apply Nat.add_le_add _ ih
    unfold cost
    split <;> omega

abbrev Floors := Vector (Vector Nat 32) 32
def atIndex (v : Floors) (i : Fin 1024) :=
  v[(⟨i.val/32,by omega⟩ : Fin 32)][(⟨i.val%32,by omega⟩ : Fin 32)]
def unitB : Nat := 134217728
def fixed : Nat := 37467+4573+18249+1080
def price (packed n : Nat) := fixed + packed + 8 + n

-- The projection totals are empirical inputs. A real byte stream must
-- realize those totals with the normalizing splits and termination bits.
def Encoded (v : Floors) (x : Choice) (m : Fin (2^32)) (n : Nat) :=
  ∃ cells w paid, atIndex v (index x) = oracle cells ∧ cells.map Cell.key = List.range 32 ∧
    QuantEnvelope.Transcript (2^24) w (total cells m) paid ∧
    2^30 ≤ w ∧ paid+2 ≤ n*8

theorem lower (v : Floors) (x : Choice) (m : Fin (2^32)) (n : Nat)
    (h : Encoded v x m n) : atIndex v (index x) ≤ n*unitB := by
  obtain ⟨cells,w,paid,eq,_,tr,b,p⟩ := h
  rw [eq]
  have loss := QuantEnvelope.transcriptBound _ _ _ _ n tr b p
  rw [Nat.mul_assoc] at loss
  exact Nat.le_trans (relax cells m) loss

def Realizes (v : Floors) (payload : Choice → Fin (2^32) → Nat) :=
  ∀ x m, Encoded v x m (payload x m)

theorem bound (v : Floors) (target : Nat)
    (cuts : ∀ i : Fin 1024, (target-1)*unitB < atIndex v i)
    (payload : Choice → Fin (2^32) → Nat) (valid : Realizes v payload)
    (x : Choice) (m : Fin (2^32)) : target ≤ payload x m := by
  have h := lower _ _ _ _ (valid x m)
  have cut := cuts (index x)
  unfold unitB at h cut
  omega
end Joint

namespace Joint
-- Price only feasible streams. This form does not require every table
-- to fit the fixed packet. The attaining witness is a replay premise.
def Feasible (v : Floors) (packed bytes : Nat) :=
  ∃ x m n, Encoded v x m n ∧ bytes = price packed n

theorem sharp (v : Floors) (packed target : Nat)
    (cuts : ∀ i : Fin 1024, (target-1)*unitB < atIndex v i)
    (x : Choice) (m : Fin (2^32)) (attain : Encoded v x m target) :
    Feasible v packed (price packed target) ∧
    ∀ b, Feasible v packed b → price packed target ≤ b := by
  refine ⟨⟨x,m,target,attain,rfl⟩,?_⟩
  intro b hb
  obtain ⟨y,t,n,h,rfl⟩ := hb
  have charge := lower _ _ _ _ h
  have cut := cuts (index y)
  unfold unitB at cut charge
  unfold price
  omega

-- Losses are in [0,16] bits, each scaled by 2^24. Ring subtraction
-- fits signed 32 bits; every window accumulator fits signed 64 bits.
theorem range (x y z t : Int)
    (a : 0 ≤ x ∧ x ≤ 16*2^24) (b : 0 ≤ y ∧ y ≤ 16*2^24)
    (c : 0 ≤ z ∧ z ≤ 16*2^24) (d : 0 ≤ t ∧ t ≤ 16*2^24) :
    -(2^31) ≤ (x-y)-(z-t) ∧ (x-y)-(z-t) < 2^31 := by omega

theorem accumulated (xs : List Int)
    (small : xs.length ≤ 327680)
    (ok : ∀ x ∈ xs, -(16*2^24) ≤ x ∧ x ≤ 16*2^24) :
    -(2^63) ≤ xs.sum ∧ xs.sum < 2^63 := by
  have linear : -(xs.length: Int)*(16*2^24) ≤ xs.sum ∧
      xs.sum ≤ (xs.length: Int)*(16*2^24) := by
    clear small
    induction xs with
    | nil => simp
    | cons x xs ih =>
      have hx := ok x (by simp)
      have rest := ih (fun v m => ok v (by simp [m]))
      simp only [List.length_cons,List.sum_cons,Int.natCast_add,Int.natCast_one]
      omega
  omega
end Joint
