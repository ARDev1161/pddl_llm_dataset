import unittest
from pddl_llm import group_service
from pddl_llm.runtime_benchmark import canonical

class GroupServiceTests(unittest.TestCase):
    def test_determinism_and_no_leakage(self):
        sets=[]
        for split in group_service.SPLITS:
            rows=list(group_service.rows(split,120))
            self.assertEqual(rows,list(group_service.rows(split,120)))
            self.assertEqual(len(rows),120)
            self.assertEqual(len({r['id'] for r in rows}),120)
            keys={(r['messages'][0]['content'], r['messages'][1]['content']) for r in rows}
            self.assertEqual(len(keys),120)
            self.assertFalse(any(keys & other for other in sets))
            sets.append(keys)
            for r in rows:canonical(r,r['messages'][-1]['content'])
    def test_independent_controls_not_in_supplement_train_utterances(self):
        import json
        from pathlib import Path
        controls=[json.loads(line) for line in Path("dataset/group_service_control.jsonl").read_text().splitlines()]
        train=list(group_service.rows("train",1200))
        self.assertFalse({r["messages"][1]["content"] for r in controls} &
                         {r["messages"][1]["content"] for r in train})
    def test_tray_is_planner_choice(self):
        rows=list(group_service.rows('train',1200)); pairs={}
        for r in rows:
            if r['intent'] in ('tea_group','cups_group'):
                pairs.setdefault(r['pair_id'],[]).append(r)
        self.assertTrue(pairs)
        for pair in pairs.values():
            self.assertEqual(len(pair),2)
            self.assertEqual({r['tray'] for r in pair},{False,True})
            self.assertEqual(pair[0]['messages'][-1],pair[1]['messages'][-1])
            self.assertEqual(pair[0]['messages'][1],pair[1]['messages'][1])
    def test_unsupported_ambiguous_and_scope(self):
        rows=list(group_service.rows('train',1200))
        for intent in ('question','ambiguous','unsupported','count_mismatch'):
            subset=[r for r in rows if r['intent']==intent]
            self.assertTrue(subset)
            self.assertTrue(all(r['messages'][-1]['content']=='NONE' for r in subset))
        self.assertTrue(any(r['intent']=='tea_group' and r['count']==4 for r in rows))
        self.assertTrue(any(r['intent']=='cups_group' and r['count']==5 for r in rows))
        self.assertTrue(all('tray' not in r['messages'][-1]['content'] for r in rows))
