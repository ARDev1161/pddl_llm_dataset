(define (domain field_survey)
 (:requirements :strips :typing :negative-preconditions)
 (:types robot location target)
 (:predicates
  (rover_at ?x0 - robot ?x1 - location)
  (adjacent ?x0 - location ?x1 - location)
  (target_site ?x0 - target ?x1 - location)
  (surveyed ?x0 - target))
 (:action move
  :parameters (?r - robot ?a - location ?b - location)
  :precondition (and (rover_at ?r ?a) (adjacent ?a ?b))
  :effect (and (not (rover_at ?r ?a)) (rover_at ?r ?b)))
 (:action perform
  :parameters (?r - robot ?x - target ?p - location)
  :precondition (and (rover_at ?r ?p) (target_site ?x ?p))
  :effect (and (surveyed ?x)))
)
