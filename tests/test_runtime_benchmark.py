import unittest
from pddl_llm import runtime_benchmark as b

ROW={"id":"smoke","morphology":"humanoid","intent":"deliver","lang":"en","messages":[
 {"role":"system","content":"Translate the operator command (often Russian) into a PDDL goal: every fact that must hold when the task is done.\nGoal predicates:\n(item_at ?i - item ?z - zone)  ; a room\n(item_on ?i - item ?s - surface)\nObjects (other names):\nmug - item\nkitchen - zone\ntable - surface\nWords marked [=x] refer to object x. Answer (and <facts>), or NONE if it is not a task."},
 {"role":"user","content":"Command: Bring the mug to kitchen table /no_think"},
 {"role":"assistant","content":"(and (item_at mug kitchen) (item_on mug table))"}]}
class RuntimeBenchmarkTests(unittest.TestCase):
 def test_reordered_facts_equal(self):
    self.assertEqual(b.score(ROW,"(and (item_on mug table) (item_at mug kitchen))"),"exact")
 def test_wrong_type(self):
    self.assertEqual(b.score(ROW,"(and (item_at mug table))"),"invalid")
 def test_valid_wrong_goal(self):
    self.assertEqual(b.score(ROW,"(and (item_at mug kitchen))"),"wrong_goal")
 def test_false_rejection(self):
    self.assertEqual(b.score(ROW,"NONE"),"false_reject")
 def test_false_accept(self):
    r={**ROW,"messages":[*ROW["messages"][:-1],{"role":"assistant","content":"NONE"}]}
    self.assertEqual(b.score(r,"(and (item_on mug table))"),"false_accept")
if __name__=="__main__": unittest.main()
