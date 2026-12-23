(define (domain home_delivery)
 (:requirements :strips :typing :negative-preconditions)
 (:types robot location target)
 (:predicates
  (robot_at ?x0 - robot ?x1 - location)
  (adjacent ?x0 - location ?x1 - location)
  (empty_cup ?x0 - target)
  (requester_at ?x0 - location)
  (stored_at ?x0 - target ?x1 - location)
  (carrying ?x0 - robot ?x1 - target)
  (free_hand ?x0 - robot))
 (:action move
  :parameters (?r - robot ?a - location ?b - location)
  :precondition (and (robot_at ?r ?a) (adjacent ?a ?b))
  :effect (and (not (robot_at ?r ?a)) (robot_at ?r ?b)))
 (:action pick
  :parameters (?r - robot ?x - target ?p - location)
  :precondition (and (robot_at ?r ?p) (stored_at ?x ?p) (free_hand ?r))
  :effect (and (not (stored_at ?x ?p)) (not (free_hand ?r)) (carrying ?r ?x)))
 (:action place
  :parameters (?r - robot ?x - target ?p - location)
  :precondition (and (robot_at ?r ?p) (carrying ?r ?x))
  :effect (and (stored_at ?x ?p) (free_hand ?r) (not (carrying ?r ?x))))
)
