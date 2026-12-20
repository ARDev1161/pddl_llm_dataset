import random
import unittest
from pddl_llm.generate import make
from pddl_llm.core import parse_goal,replay,holds,solve,read_jsonl
from pddl_llm.domains import DOMAINS
from pddl_llm.mapping import completion_allowed
from pddl_llm.validate import check

class MappingTests(unittest.TestCase):
    def test_mapping(self):
        d=DOMAINS["mapping"]
        for lang in ["en","ru","sr"]:
            for case in ["build","rebuild","unsupported"]:
                for seed in range(12):
                    row=make(d,lang,random.Random(seed),seed,case)
                    check(row,True)
                    if case=="unsupported": continue
                    g=parse_goal(row["output"]["goal"],d.predicates,row["objects"])
                    self.assertFalse(holds(set(row["initial"]),g))
                    plan=solve(d,row["objects"],row["initial"],g)
                    self.assertEqual(len(plan),3)
                    self.assertFalse(holds(replay(d,row["objects"],row["initial"],plan[:2]),g))
                    if len(row["initial"])==2:
                        prior=[("start-existing",*plan[0][1:]),*plan[1:]]
                        self.assertEqual(holds(replay(d,row["objects"],row["initial"],prior),g),case=="build")
    def test_no_premature_success(self):
        evidence=dict(job="new",slam_healthy=True,coverage_verified=True,
                      no_reachable_frontiers=True,no_unresolved_passages=True,
                      map_verified=True,commit_succeeded=True,
                      empty_start_verified=True,prior_loaded=False)
        self.assertTrue(completion_allowed("new",evidence,rebuild=True))
        for key in evidence:
            incomplete=evidence.copy()
            del incomplete[key]
            self.assertFalse(completion_allowed("new",incomplete,rebuild=True))
        self.assertFalse(completion_allowed("old",evidence,rebuild=True))
        self.assertFalse(completion_allowed("new",dict(evidence,prior_loaded=True),rebuild=True))
    def test_changed_command(self):
        r=make(DOMAINS["warehouse"],"ru",random.Random(10),0,"single")
        r["request"]="Какая погода?"
        with self.assertRaises(ValueError): check(r)
    def test_control(self):
        for row in read_jsonl("dataset/control.jsonl"):
            if row["output"]["status"]!="ok": continue
            d=DOMAINS[row["domain"]]
            goal=parse_goal(row["output"]["goal"],d.predicates,row["objects"])
            self.assertIsNotNone(solve(d,row["objects"],row["initial"],goal))
    def test_downgrade(self):
        from pddl_llm.mapping import require_mapping_goal
        g={(True,(p,"r","j")) for p in ("covered","saved")}
        require_mapping_goal("r","j",rebuild=False,literals=g)
        with self.assertRaises(ValueError):
            require_mapping_goal("r","j",rebuild=True,literals=g)
