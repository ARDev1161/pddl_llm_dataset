import json, random, unittest
from pddl_llm.core import parse_goal,parse_output,holds,replay,solve
from pddl_llm.domains import DOMAINS
from pddl_llm.generate import make
from pddl_llm.validate import check
from pddl_llm.benchmark import assess
from pddl_llm.problem import problem
class Tests(unittest.TestCase):
    def setUp(self):
        self.d=DOMAINS["home_delivery"]
        self.row=make(self.d,"ru",random.Random(20),0,"compound")
    def test_witness(self):
        self.assertEqual(check(self.row,exhaustive=True),"ok")
    def test_wrong_predicate(self):
        with self.assertRaises(ValueError): parse_goal("(and (invented x))",self.d.predicates,self.row["objects"])
    def test_wrong_type(self):
        x=next(x for x,v in self.row["objects"].items() if v["type"]=="target")
        with self.assertRaises(ValueError): parse_goal(f"(and ({self.d.at} {x} {x}))",self.d.predicates,self.row["objects"])
    def test_trailing_text(self):
        with self.assertRaises(ValueError): parse_goal(self.row["output"]["goal"]+" extra",self.d.predicates,self.row["objects"])
    def test_non_ok_schema(self):
        with self.assertRaises(ValueError): parse_output('{"status":"clarify","goal":"(and)"}',self.d.predicates,self.row["objects"])
    def test_order_invariant(self):
        g=parse_goal(self.row["output"]["goal"],self.d.predicates,self.row["objects"])
        from pddl_llm.core import goal_text
        raw=json.dumps({"status":"ok","goal":goal_text(sorted(g,reverse=True))})
        self.assertEqual(assess(self.row,raw)["exact"],1)
    def test_invalid_prediction(self):
        self.assertEqual(assess(self.row,"not json")["exact"],0)
    def test_unreachable_and_conflict(self):
        for case in ("unreachable","conflict"):
            row=make(self.d,"en",random.Random(21),0,case)
            self.assertEqual(check(row,exhaustive=True),case)
    def test_all_domains_cases_languages(self):
        from pddl_llm.generate import CASES,LANGS
        for d in DOMAINS.values():
            if d.mode in ("mapping","docking"): continue
            for lang in LANGS:
                for case in set(CASES):
                    with self.subTest(d=d.name,lang=lang,case=case):
                        row=make(d,lang,random.Random(42),0,case)
                        check(row)
                        if row["output"]["goal"] or row["candidate_goal"]:
                            self.assertIn("(:goal ",problem(row))
    def test_assignment(self):
        d=DOMAINS["lab_custody"]
        r=make(d,"sr",random.Random(12),0,"compound")
        self.assertEqual(check(r,exhaustive=True),"ok")
if __name__=="__main__":unittest.main()
