import unittest
from pddl_llm import morphology_runtime as m
from pddl_llm.core import parse_goal

class MorphologyRuntimeTests(unittest.TestCase):
    def test_deterministic_and_disjoint_splits(self):
        datasets = [list(m.rows(s, 180)) for s in m.SPLITS]
        self.assertEqual(datasets[0], list(m.rows("train", 180)))
        keys = [{(j["command"], j["domain"], tuple(tuple(o[:3]) for o in j["objects"])) for _,j,meta in ds} for ds in datasets]
        for i in range(3):
            for j in range(i):
                self.assertFalse(keys[i] & keys[j])
        self.assertFalse({x[2]["template"] for x in datasets[0]} & {x[2]["template"] for x in datasets[2]})
    def test_grounding_matches_domain_schema(self):
        for split in m.SPLITS:
            for _, job, meta in m.rows(split, 600):
                if job["goal"]:
                    preds = {p["name"]: {"types": p["types"]} for p in meta["schema"].values()}
                    objects = {o[0]: {"type": o[1]} for o in job["objects"]}
                    parse_goal(job["goal"], preds, objects)
                else:
                    self.assertTrue(meta["negative"])
    def test_all_profiles_and_intents_covered(self):
        ds = list(m.rows("train", 1200))
        self.assertEqual(set(m.PROFILES["train"]), {meta["profile"] for _,_,meta in ds})
        self.assertEqual(set(m.INTENTS), {meta["intent"] for _,_,meta in ds})
        self.assertTrue(any(meta["intent"]=="run" and not j["goal"] for _,j,meta in ds))
        self.assertTrue(any(meta["intent"]=="place" and j["goal"] for _,j,meta in ds))
        self.assertEqual({"ru", "en", "sr"}, {meta["lang"] for _,_,meta in ds})
    def test_ordinary_navigation_never_requires_running(self):
        for _,job,meta in m.rows("train",1200):
            if meta["intent"]=="navigate" and job["goal"]:
                self.assertNotIn(meta["schema"].get("run",{}).get("name","__absent__"),job["goal"])
    def test_prompt_capture_rejects_wrong_subrequest(self):
        from pddl_llm.runtime import goal_messages
        valid=[{"role":"system","content":"Translate the operator command (often Russian) into a PDDL goal: every fact that must hold when the task is done.\nGoal predicates:\n(at ?r - robot ?z - zone)\nObjects (other names):\nrobot - robot"},{"role":"user","content":"Command: Go"},{"role":"assistant","content":"(and (at robot kitchen))"}]
        self.assertEqual(goal_messages({"ok":True,"messages":valid})[-2]["content"], "Command: Go /no_think")
        invalid=[dict(x) for x in valid];invalid[0]["content"]="A robot got a command with one word it does not know: Answer with the number."
        self.assertIsNone(goal_messages({"ok":True,"messages":invalid}))
if __name__=="__main__":
    unittest.main()
