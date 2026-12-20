(define (domain hospital_supply)
 (:requirements :strips :typing :negative-preconditions)
 (:types robot location target)
 (:predicates
  (porter_at ?x0 - robot ?x1 - location)
  (adjacent ?x0 - location ?x1 - location)
  (delivered_to ?x0 - target ?x1 - location)
  (carrying ?x0 - robot ?x1 - target)
  (free_hand ?x0 - robot))
 (:action move
  :parameters (?r - robot ?a - location ?b - location)
  :precondition (and (porter_at ?r ?a) (adjacent ?a ?b))
  :effect (and (not (porter_at ?r ?a)) (porter_at ?r ?b)))
 (:action pick
  :parameters (?r - robot ?x - target ?p - location)
  :precondition (and (porter_at ?r ?p) (delivered_to ?x ?p) (free_hand ?r))
  :effect (and (not (delivered_to ?x ?p)) (not (free_hand ?r)) (carrying ?r ?x)))
 (:action place
  :parameters (?r - robot ?x - target ?p - location)
  :precondition (and (porter_at ?r ?p) (carrying ?r ?x))
  :effect (and (delivered_to ?x ?p) (free_hand ?r) (not (carrying ?r ?x))))
)
