(define (domain warehouse)
 (:requirements :strips :typing :negative-preconditions)
 (:types robot location target)
 (:predicates
  (vehicle_at ?x0 - robot ?x1 - location)
  (adjacent ?x0 - location ?x1 - location)
  (stocked_in ?x0 - target ?x1 - location)
  (carrying ?x0 - robot ?x1 - target)
  (free_hand ?x0 - robot))
 (:action move
  :parameters (?r - robot ?a - location ?b - location)
  :precondition (and (vehicle_at ?r ?a) (adjacent ?a ?b))
  :effect (and (not (vehicle_at ?r ?a)) (vehicle_at ?r ?b)))
 (:action pick
  :parameters (?r - robot ?x - target ?p - location)
  :precondition (and (vehicle_at ?r ?p) (stocked_in ?x ?p) (free_hand ?r))
  :effect (and (not (stocked_in ?x ?p)) (not (free_hand ?r)) (carrying ?r ?x)))
 (:action place
  :parameters (?r - robot ?x - target ?p - location)
  :precondition (and (vehicle_at ?r ?p) (carrying ?r ?x))
  :effect (and (stocked_in ?x ?p) (free_hand ?r) (not (carrying ?r ?x))))
)
