(define (domain factory_quality)
 (:requirements :strips :typing :negative-preconditions)
 (:types robot location target)
 (:predicates
  (inspector_at ?x0 - robot ?x1 - location)
  (adjacent ?x0 - location ?x1 - location)
  (target_site ?x0 - target ?x1 - location)
  (certified ?x0 - target))
 (:action move
  :parameters (?r - robot ?a - location ?b - location)
  :precondition (and (inspector_at ?r ?a) (adjacent ?a ?b))
  :effect (and (not (inspector_at ?r ?a)) (inspector_at ?r ?b)))
 (:action perform
  :parameters (?r - robot ?x - target ?p - location)
  :precondition (and (inspector_at ?r ?p) (target_site ?x ?p))
  :effect (and (certified ?x)))
)
