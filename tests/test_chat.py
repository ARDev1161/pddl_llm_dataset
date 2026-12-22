import json, random, unittest
from pddl_llm.chat import chat_row, chat_stream, KINDS, ALIASES
from pddl_llm.core import parse_output
from pddl_llm.domains import DOMAINS
from pddl_llm.validate import check

class ChatTests(unittest.TestCase):
    """Operator chat phrasings: questions and fragments get no goal, aliases map to the zone."""
    def test_rows_valid_in_all_domains_and_languages(self):
        expect={"question":"unsupported","alias":"ok","everyday":"unknown_object"}
        names=[d for d in DOMAINS.values() if d.split=="train" and d.mode not in ("mapping","docking")]
        for d in names:
            for lang in ("en","ru","sr"):
                for kind in KINDS:
                    with self.subTest(d=d.name,lang=lang,kind=kind):
                        row=chat_row(d,lang,random.Random(hash((d.name,lang,kind))%1000).getrandbits(64),7,"chat_"+kind)
                        self.assertEqual(check(row),expect[kind])

    def test_alias_goal_is_the_labelled_zone(self):
        d=DOMAINS["home_delivery"]
        for seed in range(40):
            row=chat_row(d,"ru",seed,1,"chat_alias")
            _,goal=parse_output(json.dumps(row["output"]),d.predicates,row["objects"])
            (_,(_,_,zone)),=goal
            label=row["objects"][zone]["label"]
            self.assertIn(row["request"].removeprefix("Пожалуйста, ").rstrip("."),
                          [c[0].lower()+c[1:] if row["request"].startswith("Пожалуйста") else c
                           for c in ALIASES[label][1].split("|")])

    def test_stream_is_deterministic(self):
        a=[(d.name,l,c,k) for d,l,c,k in chat_stream(5)]
        b=[(d.name,l,c,k) for d,l,c,k in chat_stream(5)]
        self.assertEqual(a,b)
        self.assertEqual(len(a),3*480)
        rows=[chat_row(DOMAINS[d],l,k,0,c) for d,l,c,k in a[:200]]
        self.assertTrue(any("«" not in r["request"] for r in rows if r["case"]=="chat_question"))
