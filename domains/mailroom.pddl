(define (domain mailroom)
 (:requirements :strips :typing :negative-preconditions)
 (:types robot location target)
 (:predicates
  (courier_at ?x0 - robot ?x1 - location)
  (adjacent ?x0 - location ?x1 - location)
  (mail_at ?x0 - target ?x1 - location)
  (carrying ?x0 - robot ?x1 - target)
  (free_hand ?x0 - robot))
 (:action move
  :parameters (?r - robot ?a - location ?b - location)
  :precondition (and (courier_at ?r ?a) (adjacent ?a ?b))
  :effect (and (not (courier_at ?r ?a)) (courier_at ?r ?b)))
 (:action pick
  :parameters (?r - robot ?x - target ?p - location)
  :precondition (and (courier_at ?r ?p) (mail_at ?x ?p) (free_hand ?r))
  :effect (and (not (mail_at ?x ?p)) (not (free_hand ?r)) (carrying ?r ?x)))
 (:action place
  :parameters (?r - robot ?x - target ?p - location)
  :precondition (and (courier_at ?r ?p) (carrying ?r ?x))
  :effect (and (mail_at ?x ?p) (free_hand ?r) (not (carrying ?r ?x))))
)
