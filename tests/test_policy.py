import unittest, random, json
from pddl_llm.generate import make
from pddl_llm.domains import DOMAINS
from pddl_llm.core import parse_goal,parse_output
from pddl_llm.policy import gate,cup_decision
from pddl_llm.benchmark import assess

class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.d=DOMAINS["home_delivery"]
        self.make=lambda c:make(self.d,"ru",random.Random(123),0,c)
        row=self.make("cup_any")
        self.args=(self.d,row["objects"],row["initial"],"ru")
        self.row=row
    def test_cup(self):
        out=cup_decision(*self.args)
        self.assertEqual(out.action,"plan")
        self.assertEqual(out.goal,self.row["output"]["goal"])
        other=self.make("cup_other")
        self.assertNotEqual(other["output"]["goal"],out.goal)
        self.assertEqual(cup_decision(*self.args,required=set()).action,"ask")
        unverified={k for k,v in self.row["objects"].items() if v["type"]=="target" and ("empty_cup",k) not in self.row["initial"]}
        self.assertEqual(cup_decision(*self.args,required=unverified).action,"ask")
        self.assertEqual(cup_decision(*self.args,required=unverified,pending=True).action,"wait")
        allowed={x[1] for x in self.row["initial"] if x[0]=="empty_cup" and x[1] not in out.goal}
        self.assertEqual(cup_decision(*self.args,required=allowed).goal,other["output"]["goal"])
        for seed in range(15):
            facts=self.row["initial"].copy()
            random.Random(seed).shuffle(facts)
            self.assertEqual(cup_decision(self.d,self.row["objects"],facts,"ru"),out)
    def test_question(self):
        for lang in ["ru","en","sr"]:
            r=make(self.d,lang,random.Random(5),1,"clarify")
            raw=json.dumps(r["output"])
            self.assertEqual(gate(r,raw,allowed_goals=[]).message.count("?"),1)
            self.assertEqual(gate(r,raw,pending=True,allowed_goals=[]).action,"wait")
            self.assertEqual(gate(r,raw,cancelled=True,allowed_goals=[]).action,"cancel")
            self.assertEqual(assess(r,raw)["exact"],1)
            self.assertEqual(assess(r,json.dumps(dict(r["output"],choices=r["output"]["choices"][::-1])))["exact"],0)
    def test_no_substitution(self):
        r=self.row;raw=json.dumps(r["output"])
        goal=parse_goal(r["output"]["goal"],self.d.predicates,r["objects"])
        self.assertEqual(gate(r,raw,allowed_goals=[]).action,"ask")
        self.assertEqual(gate(r,raw,allowed_goals=[goal]).action,"plan")
        unnecessary=json.dumps(dict(status="clarify",goal=None,slot="target",choices=sorted(x[1] for x in r["initial"] if x[0]=="empty_cup")))
        self.assertEqual(gate(r,unnecessary,allowed_goals=[goal]).action,"plan")
        self.assertEqual(gate(r,"invalid",allowed_goals=[]).action,"retry_parser")
        for s in ("conflict","unknown_object","unsupported","unreachable"):
            self.assertEqual(gate(r,json.dumps(dict(status=s,goal=None)),allowed_goals=[]).action,"ask")
