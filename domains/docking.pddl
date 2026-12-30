(define (domain docking)
 (:requirements :strips :typing :negative-preconditions)
 (:types robot location)
 (:predicates
  (position ?x0 - robot ?x1 - location)
  (adjacent ?x0 - location ?x1 - location)
  (station ?x0 - location)
  (docked ?x0 - robot ?x1 - location)
  (full ?x0 - robot))
 (:action drive
  :parameters (?r - robot ?p - location ?q - location)
  :precondition (and (position ?r ?p) (adjacent ?p ?q) (not (docked ?r ?p)))
  :effect (and (not (position ?r ?p)) (position ?r ?q)))
 (:action connect
  :parameters (?r - robot ?p - location)
  :precondition (and (position ?r ?p) (station ?p))
  :effect (and (docked ?r ?p)))
 (:action recharge
  :parameters (?r - robot ?p - location)
  :precondition (and (docked ?r ?p))
  :effect (and (full ?r)))
 (:action disconnect
  :parameters (?r - robot ?p - location)
  :precondition (and (docked ?r ?p))
  :effect (and (not (docked ?r ?p))))
)
