namespace PagingGap

abbrev Trace := List Nat
abbrev Cost := Trace → Nat

def saves (f l : Cost) (d : Nat) (w : Trace) : Prop := f w + d ≤ l w

def minimumLength (p : Trace → Prop) (n : Nat) : Prop :=
  (∃ w, w.length = n ∧ p w) ∧ (∀ w, p w → n ≤ w.length)

-- The band theorem is a hypothesis. No cache transitions or uniqueness
-- assertions are part of this conditional proposition.
theorem minimum_specializes (f l : Cost) (k : Nat) (hk : 2 ≤ k)
    (band : ∀ d : Nat, 1 ≤ d → d < k → minimumLength (saves f l d) (k + 2 + d)) :
    minimumLength (fun w => f w < l w) (k + 3) :=
  band 1 (Nat.le_refl 1) hk

end PagingGap
