import unittest
from pddl_llm.augment import KINDS,FAMILIES,build,check_groups
from pddl_llm.benchmark import group_scores
from pddl_llm.domains import DOMAINS
from pddl_llm.validate import check

class AugmentationTests(unittest.TestCase):
    def test_all_variants(self):
        for name in FAMILIES:
            for lang in ("en","ru","sr"):
                rows=[build(DOMAINS[name],lang,5432,i,"aug_"+k) for i,k in enumerate(KINDS)]
                self.assertEqual(check_groups(rows),1)
                for r in rows: check(r,True)
                rows[4]["output"]=rows[0]["output"]
                with self.assertRaises(ValueError): check_groups(rows)

    def test_groups(self):
        correct=dict.fromkeys(KINDS,1)
        scores=group_scores({"a":correct,"b":dict(correct,change=0),"c":{"base":1}})
        self.assertEqual(scores,dict(complete_groups=2,group_exact=0.5))
