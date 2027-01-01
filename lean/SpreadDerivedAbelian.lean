import ChallengeDeps
import Mathlib.Tactic
import Mathlib.GroupTheory.Commutator.Basic
import Mathlib.GroupTheory.SpecificGroups.Cyclic.Basic
import Mathlib.GroupTheory.Subgroup.Simple
import Mathlib.GroupTheory.OrderOfElement

open SpreadOfAFiniteGroup
set_option autoImplicit false
noncomputable section

namespace Fresh

variable {G : Type*} [Group G] [Finite G]

/-- Если `G ⧸ N` циклично, то коммутант `G` лежит в `N`. -/
lemma commutator_le_of_isCyclic_quotient (N : Subgroup G) [N.Normal] [Nontrivial N]
    (hcyc : IsCyclic (G ⧸ N)) : _root_.commutator G ≤ N := by
  have : IsMulCommutative (G ⧸ N) := IsCyclic.isMulCommutative
  exact (Subgroup.Normal.quotient_commutative_iff_commutator_le (N := N)).mp this

/-- Если `G` неабелева, то её коммутант нетривиален. -/
lemma derived_ne_bot
    (hnb : ¬ ∀ a b : G, a * b = b * a) :
    (_root_.commutator G : Subgroup G) ≠ ⊥ := by
  intro hbot
  have hcomm : IsMulCommutative G := (commutator_eq_bot_iff G).mp hbot
  exact hnb (fun a b => hcomm.is_comm.comm a b)

/-- Минимальность коммутанта при условии цикличности всех нетривиальных факторов. -/
lemma derived_minimal
    (hH : ∀ (N : Subgroup G) [N.Normal] [Nontrivial N], IsCyclic (G ⧸ N))
    (K : Subgroup G) [K.Normal] (hK : K ≠ ⊥)
    (hKD : K ≤ (_root_.commutator G : Subgroup G)) :
    K = (_root_.commutator G : Subgroup G) := by
  haveI : Nontrivial K := K.nontrivial_iff_ne_bot.mpr hK
  have hcyc : IsCyclic (G ⧸ K) := hH K
  have hDK : _root_.commutator G ≤ K := commutator_le_of_isCyclic_quotient K hcyc
  exact le_antisymm hKD hDK

end Fresh

namespace Fresh

variable {G : Type*} [Group G] [Finite G]

/-- Неабелева группа нетривиальна. -/
lemma nontrivial_of_not_forall_comm (hnb : ¬ ∀ a b : G, a * b = b * a) : Nontrivial G := by
  rcases subsingleton_or_nontrivial G with h | h
  · exfalso
    exact hnb (fun a b => by rw [Subsingleton.elim a b])
  · exact h

/-- При условии цикличности всех нетривиальных факторов коммутант содержится
в любой нетривиальной нормальной подгруппе. -/
lemma commutator_le_of_nontrivial_normal
    (hH : ∀ (N : Subgroup G) [N.Normal] [Nontrivial N], IsCyclic (G ⧸ N))
    (M : Subgroup G) [M.Normal] (hM : M ≠ ⊥) :
    _root_.commutator G ≤ M := by
  haveI : Nontrivial M := M.nontrivial_iff_ne_bot.mpr hM
  exact commutator_le_of_isCyclic_quotient M (hH M)

/-- Если `G` неабелева и все её нетривиальные факторы цикличны, то коммутант —
минимальная нормальная подгруппа (всякая нетривиальная нормальная подгруппа,
лежащая в коммутанте, совпадает с ним). -/
lemma derived_minimal_normal
    (hH : ∀ (N : Subgroup G) [N.Normal] [Nontrivial N], IsCyclic (G ⧸ N))
    (hnb : ¬ ∀ a b : G, a * b = b * a)
    (K : Subgroup G) [K.Normal] (hK : K ≠ ⊥)
    (hKD : K ≤ (_root_.commutator G : Subgroup G)) :
    K = (_root_.commutator G : Subgroup G) :=
  derived_minimal hH K hK hKD

/-- Если коммутант совпадает с `G` (совершенный случай) и все нетривиальные
факторы цикличны, то `G` — конечная простая неабелева группа. -/
lemma isSimpleGroup_of_commutator_eq_top
    (hH : ∀ (N : Subgroup G) [N.Normal] [Nontrivial N], IsCyclic (G ⧸ N))
    (hnb : ¬ ∀ a b : G, a * b = b * a)
    (hD : (_root_.commutator G : Subgroup G) = ⊤) :
    IsSimpleGroup G := by
  haveI hGnt : Nontrivial G := nontrivial_of_not_forall_comm hnb
  refine ⟨fun N hN => ?_⟩
  by_cases hbot : N = ⊥
  · exact Or.inl hbot
  · right
    have hle : _root_.commutator G ≤ N :=
      commutator_le_of_nontrivial_normal hH N hbot
    rw [hD] at hle
    exact top_le_iff.mp hle

/-- Несовершенный случай: если коммутант собственный, то фактор по нему —
нетривиальная циклическая группа. -/
lemma quotient_commutator_isCyclic_of_ne_top
    (hH : ∀ (N : Subgroup G) [N.Normal] [Nontrivial N], IsCyclic (G ⧸ N))
    (hnb : ¬ ∀ a b : G, a * b = b * a)
    (hD : (_root_.commutator G : Subgroup G) ≠ ⊤) :
    IsCyclic (G ⧸ (_root_.commutator G : Subgroup G)) ∧
      Nontrivial (G ⧸ (_root_.commutator G : Subgroup G)) := by
  have hDne : (_root_.commutator G : Subgroup G) ≠ ⊥ := derived_ne_bot hnb
  haveI : Nontrivial (_root_.commutator G : Subgroup G) :=
    (_root_.commutator G : Subgroup G).nontrivial_iff_ne_bot.mpr hDne
  exact ⟨hH _, QuotientGroup.nontrivial_iff.mpr hD⟩

end Fresh
