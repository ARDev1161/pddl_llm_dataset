import unittest
from pddl_llm.train import encode
from pddl_llm.core import read_jsonl,parse_output,solve
from pddl_llm.domains import DOMAINS
import json

class ExpansionTests(unittest.TestCase):
    def test_probe(self):
        rows=list(read_jsonl("dataset/probe.jsonl"))
        self.assertEqual(len(rows),33)
        for row in rows:
            d=DOMAINS[row["domain"]]
            status,goal=parse_output(json.dumps(row["output"]),d.predicates,row["objects"])
            if status=="ok":
                self.assertTrue(solve(d,row["objects"],row["initial"],goal))
            if status=="unreachable":
                self.assertIsNone(solve(d,row["objects"],row["initial"],{(True,("stored_at","m2","room11"))}))

    def test_training_mask(self):
        class Stub:
            eos_token_id=99
            def apply_chat_template(self,msgs,**kw):
                assert not kw["enable_thinking"] and kw["add_generation_prompt"]
                assert [m["role"] for m in msgs]==["system","user"]
                return "PROMPT"
            def __call__(self,s,**kw):
                return dict(input_ids=[1,2,3] if s=="PROMPT" else [4,5])
        r=next(read_jsonl("dataset/probe.jsonl"))
        self.assertEqual(encode(Stub(),r,6)["labels"],[-100,-100,-100,4,5,99])
        with self.assertRaises(ValueError): encode(Stub(),r,5)
