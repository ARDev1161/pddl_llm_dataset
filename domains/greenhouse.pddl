(define (domain greenhouse)
 (:requirements :strips :typing :negative-preconditions)
 (:types robot location target)
 (:predicates
  (tender_at ?x0 - robot ?x1 - location)
  (adjacent ?x0 - location ?x1 - location)
  (target_site ?x0 - target ?x1 - location)
  (irrigating ?x0 - target))
 (:action move
  :parameters (?r - robot ?a - location ?b - location)
  :precondition (and (tender_at ?r ?a) (adjacent ?a ?b))
  :effect (and (not (tender_at ?r ?a)) (tender_at ?r ?b)))
 (:action perform
  :parameters (?r - robot ?x - target ?p - location)
  :precondition (and (tender_at ?r ?p) (target_site ?x ?p))
  :effect (and (irrigating ?x)))
 (:action reverse
  :parameters (?r - robot ?x - target ?p - location)
  :precondition (and (tender_at ?r ?p) (target_site ?x ?p))
  :effect (and (not (irrigating ?x))))
)
