(define (domain access_control)
 (:requirements :strips :typing :negative-preconditions)
 (:types robot location target)
 (:predicates
  (guard_at ?x0 - robot ?x1 - location)
  (adjacent ?x0 - location ?x1 - location)
  (target_site ?x0 - target ?x1 - location)
  (unlocked ?x0 - target))
 (:action move
  :parameters (?r - robot ?a - location ?b - location)
  :precondition (and (guard_at ?r ?a) (adjacent ?a ?b))
  :effect (and (not (guard_at ?r ?a)) (guard_at ?r ?b)))
 (:action perform
  :parameters (?r - robot ?x - target ?p - location)
  :precondition (and (guard_at ?r ?p) (target_site ?x ?p))
  :effect (and (unlocked ?x)))
 (:action reverse
  :parameters (?r - robot ?x - target ?p - location)
  :precondition (and (guard_at ?r ?p) (target_site ?x ?p))
  :effect (and (not (unlocked ?x))))
)
