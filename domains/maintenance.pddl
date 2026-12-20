(define (domain maintenance)
 (:requirements :strips :typing :negative-preconditions)
 (:types robot location target)
 (:predicates
  (technician_at ?x0 - robot ?x1 - location)
  (adjacent ?x0 - location ?x1 - location)
  (target_site ?x0 - target ?x1 - location)
  (enabled ?x0 - target))
 (:action move
  :parameters (?r - robot ?a - location ?b - location)
  :precondition (and (technician_at ?r ?a) (adjacent ?a ?b))
  :effect (and (not (technician_at ?r ?a)) (technician_at ?r ?b)))
 (:action perform
  :parameters (?r - robot ?x - target ?p - location)
  :precondition (and (technician_at ?r ?p) (target_site ?x ?p))
  :effect (and (enabled ?x)))
 (:action reverse
  :parameters (?r - robot ?x - target ?p - location)
  :precondition (and (technician_at ?r ?p) (target_site ?x ?p))
  :effect (and (not (enabled ?x))))
)
