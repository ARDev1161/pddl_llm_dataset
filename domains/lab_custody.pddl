(define (domain lab_custody)
 (:requirements :strips :typing :negative-preconditions)
 (:types robot location target recipient)
 (:predicates
  (assistant_at ?x0 - robot ?x1 - location)
  (adjacent ?x0 - location ?x1 - location)
  (assigned_to ?x0 - target ?x1 - recipient)
  (sample_site ?x0 - target ?x1 - location)
  (unassigned ?x0 - target))
 (:action move
  :parameters (?r - robot ?a - location ?b - location)
  :precondition (and (assistant_at ?r ?a) (adjacent ?a ?b))
  :effect (and (not (assistant_at ?r ?a)) (assistant_at ?r ?b)))
 (:action assign
  :parameters (?r - robot ?x - target ?p - location ?y - recipient)
  :precondition (and (assistant_at ?r ?p) (sample_site ?x ?p) (unassigned ?x))
  :effect (and (assigned_to ?x ?y) (not (unassigned ?x))))
 (:action release
  :parameters (?r - robot ?x - target ?p - location ?y - recipient)
  :precondition (and (assistant_at ?r ?p) (sample_site ?x ?p) (assigned_to ?x ?y))
  :effect (and (not (assigned_to ?x ?y)) (unassigned ?x)))
)
