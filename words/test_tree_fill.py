import json
from copy import deepcopy
from urllib.parse import parse_qs, urlsplit

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from . import pedigrees, tree_fill, tree_practice
from .tree_skills import SKILLS


class TreeFillTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.data = json.loads(tree_fill.SOURCE.read_text(encoding="utf-8"))
        cls.questions = tree_fill.get_fill_questions()

    def test_every_family_has_a_distinct_new_target_and_sentence(self):
        families = {t["id"]: t["nodes"] for t in pedigrees.load_data()["trees"]}
        original = json.loads(tree_practice.SOURCE.read_text(encoding="utf-8"))
        used = {row["word"] for kind in ("form", "apply") for row in original[kind]}
        examples = {row["sentence"].casefold() for row in original["apply"]}
        self.assertEqual(len(self.questions), 100)
        self.assertCountEqual((q["base"] for q in self.questions), list(families))
        for q in self.questions:
            with self.subTest(question=q["id"]):
                self.assertEqual(q["kind"], "fill")
                self.assertEqual(q["id"], "fill-" + q["word"])
                self.assertEqual(q["answer"], q["word"])
                self.assertNotIn(q["answer"], used)
                self.assertNotEqual(q["base"], q["answer"])
                self.assertEqual(q["choices"], [])
                self.assertIn(q["skill"], SKILLS)
                self.assertEqual(q["target"].count("___"), 1)
                self.assertEqual(q["target"].replace("___", q["answer"]), q["speech"])
                self.assertNotIn(q["speech"].casefold(), examples)
                for field in ("hint", "hint2", "prompt", "target"):
                    self.assertNotIn(q["answer"], q[field].casefold())
                nodes = families[q["base"]]
                self.assertEqual(q["relatives"], [node["en"] for node in nodes])
                self.assertEqual(parse_qs(urlsplit(q["url"]).query), {
                    "root": ["family"], "branch": ["family-" + q["base"]], "word": [q["word"]],
                })

    def test_formation_follows_parent_links_and_order_does_not_change_ids(self):
        by_id = {q["id"]: q for q in self.questions}
        reordered = deepcopy(self.data)
        reordered["questions"].reverse()
        self.assertEqual({q["id"]: q for q in tree_fill.build_fill_questions(reordered)}, by_id)
        self.assertEqual(by_id["fill-rewritten"]["formation"], "write → rewrite → rewritten")
        self.assertEqual(by_id["fill-knew"]["formation"], "know → knew")
        self.assertEqual(by_id["fill-impatiently"]["formation"], "patient → impatient → impatiently")
        self.assertEqual(by_id["fill-tries"]["formation"], "try → tries")
        self.assertEqual(by_id["fill-planners"]["formation"], "plan → planner → planners")

    def test_reject_missing_or_duplicate_families_and_bad_fields(self):
        for rows in ([], self.data["questions"][:-1], self.data["questions"] * 2, [None]):
            with self.assertRaises(ImproperlyConfigured):
                tree_fill.build_fill_questions({**self.data, "questions": rows})
        example = next(node["example"]["en"] for t in pedigrees.load_data()["trees"]
                       for node in t["nodes"] if node["en"] == "careless")
        bad = ({"word": "care"}, {"word": "carenot"}, {"word": []},
               {"prompt": "写出 careless"}, {"hint": "请填Careless即可。"}, {"hint2": "答案是 careless。"},
               {"hint": "Only English"}, {"hint2": ""}, {"skill": "missing"}, {"answer": "careless"},
               {"sentence": example}, {"sentence": "It was very ___ of me."},
               {"sentence": "She is careless and he is careless too."})
        for fields in bad:
            with self.subTest(fields=fields), self.assertRaises(ImproperlyConfigured):
                data = deepcopy(self.data)
                row = next(r for r in data["questions"] if r["word"] == "careless")
                row.update(fields)
                tree_fill.build_fill_questions(data)
