(define (domain cleaning)
 (:requirements :strips :typing :negative-preconditions)
 (:types robot location target)
 (:predicates
  (cleaner_at ?x0 - robot ?x1 - location)
  (adjacent ?x0 - location ?x1 - location)
  (target_site ?x0 - target ?x1 - location)
  (clean ?x0 - target))
 (:action move
  :parameters (?r - robot ?a - location ?b - location)
  :precondition (and (cleaner_at ?r ?a) (adjacent ?a ?b))
  :effect (and (not (cleaner_at ?r ?a)) (cleaner_at ?r ?b)))
 (:action perform
  :parameters (?r - robot ?x - target ?p - location)
  :precondition (and (cleaner_at ?r ?p) (target_site ?x ?p))
  :effect (and (clean ?x)))
)
