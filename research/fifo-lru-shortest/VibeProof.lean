namespace PagingOne

def fifoStep (resident : Option Nat) (page : Nat) : Option Nat × Nat :=
  if resident = some page then (resident, 0) else (some page, 1)

def lruStep (resident : Option Nat) (page : Nat) : Option Nat × Nat :=
  (some page, if resident = some page then 0 else 1)

def misses (step : Option Nat → Nat → Option Nat × Nat) : Option Nat → List Nat → Nat
  | _, [] => 0
  | resident, page :: tail =>
    let pair := step resident page
    pair.2 + misses step pair.1 tail

theorem steps_agree (resident : Option Nat) (page : Nat) :
    fifoStep resident page = lruStep resident page := by
  unfold fifoStep lruStep
  by_cases h : resident = some page
  · rw [if_pos h, if_pos h, h]
  · rw [if_neg h, if_neg h]

theorem all_agree (resident : Option Nat) (word : List Nat) :
    misses fifoStep resident word = misses lruStep resident word := by
  induction word generalizing resident with
  | nil => rfl
  | cons page tail ih =>
    change (fifoStep resident page).2 + misses fifoStep (fifoStep resident page).1 tail =
      (lruStep resident page).2 + misses lruStep (lruStep resident page).1 tail
    rw [steps_agree, ih]

theorem empty_agree (word : List Nat) :
    misses fifoStep none word = misses lruStep none word :=
  all_agree none word

end PagingOne
