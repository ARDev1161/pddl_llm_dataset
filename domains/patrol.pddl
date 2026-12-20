(define (domain patrol)
 (:requirements :strips :typing :negative-preconditions)
 (:types robot location target)
 (:predicates
  (patrol_at ?x0 - robot ?x1 - location)
  (adjacent ?x0 - location ?x1 - location)
  (target_site ?x0 - target ?x1 - location)
  (checked ?x0 - target))
 (:action move
  :parameters (?r - robot ?a - location ?b - location)
  :precondition (and (patrol_at ?r ?a) (adjacent ?a ?b))
  :effect (and (not (patrol_at ?r ?a)) (patrol_at ?r ?b)))
 (:action perform
  :parameters (?r - robot ?x - target ?p - location)
  :precondition (and (patrol_at ?r ?p) (target_site ?x ?p))
  :effect (and (checked ?x)))
)
