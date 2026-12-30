(define (domain mapping)
 (:requirements :strips :typing :negative-preconditions)
 (:types robot job)
 (:predicates
  (pending ?x0 - robot ?x1 - job)
  (prior ?x0 - robot ?x1 - job)
  (running ?x0 - robot ?x1 - job)
  (fresh ?x0 - robot ?x1 - job)
  (covered ?x0 - robot ?x1 - job)
  (saved ?x0 - robot ?x1 - job))
 (:action start-empty
  :parameters (?r - robot ?j - job)
  :precondition (and (pending ?r ?j))
  :effect (and (not (pending ?r ?j)) (running ?r ?j) (fresh ?r ?j)))
 (:action start-existing
  :parameters (?r - robot ?j - job)
  :precondition (and (pending ?r ?j) (prior ?r ?j))
  :effect (and (not (pending ?r ?j)) (running ?r ?j)))
 (:action explore-all
  :parameters (?r - robot ?j - job)
  :precondition (and (running ?r ?j))
  :effect (and (not (running ?r ?j)) (covered ?r ?j)))
 (:action verify-and-save
  :parameters (?r - robot ?j - job)
  :precondition (and (covered ?r ?j))
  :effect (and (saved ?r ?j)))
)
