import json
import re
from urllib.parse import parse_qs, urlsplit

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from . import pedigrees, tree_fill
from .tree_practice import answer_mode, get_questions, lesson
from .tree_recall_family import SOURCE, build_family_questions, get_family_questions
from .tree_review import mark_answer
from .tree_skills import SKILLS


class RecallFamilyTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.data = json.loads(SOURCE.read_text(encoding="utf-8"))
        cls.questions = get_family_questions()
        cls.families = {tree["id"]: {node["en"]: node for node in tree["nodes"]}
                        for tree in pedigrees.load_data()["trees"]}

    def test_cover_remaining_choice_targets_with_new_sentences(self):
        other = [q for q in get_questions() if q.get("recall_mode") != "family"]
        written = {q["word"] for q in other if answer_mode(q) in ("spell", "reading", "fill")}
        links = {q["url"] for q in other if answer_mode(q) in ("form", "apply", "sentence")
                 and parse_qs(urlsplit(q["url"]).query)["root"] == ["family"] and q["word"] not in written}
        self.assertEqual(len(self.questions), 185)
        self.assertEqual(len({q["base"] for q in self.questions}), 90)
        self.assertCountEqual((q["url"] for q in self.questions), links)
        sentences = {q["speech"].casefold() for q in self.questions}
        self.assertEqual(len(sentences), len(self.questions))
        self.assertTrue(sentences.isdisjoint(q["speech"].casefold() for q in other))
        reversed_data = {**self.data, "questions": self.data["questions"][::-1]}
        self.assertEqual(build_family_questions(reversed_data), self.questions[::-1])

    def test_masked_target_hints_and_grading(self):
        for q in self.questions:
            word = q["word"]
            with self.subTest(word=word):
                self.assertEqual((q["kind"], q["id"], q["recall_mode"]), ("recall", "recall-" + word, "family"))
                self.assertEqual((answer_mode(q), q["choices"], q["answer"]), ("fill", [], word))
                self.assertIn(q["skill"], SKILLS)
                self.assertEqual(q["target"].count("___"), 1)
                self.assertEqual(q["target"].replace("___", word), q["speech"])
                self.assertNotIn(word, q["target"].lower())
                self.assertNotEqual(q["hint"], q["hint2"])
                for clue in ("prompt", "hint", "hint2"):
                    self.assertNotIn(word, re.sub("[^a-z]", "", q[clue].lower()))
                self.assertEqual(mark_answer(q, " " + word.upper() + " "), (word, True))
                self.assertEqual(mark_answer(q, q["base"]), (q["base"], False))

    def test_formation_and_explanation_return_to_the_exact_node(self):
        by_word = {q["word"]: q for q in self.questions}
        self.assertEqual(by_word["carefully"]["target"], "Please carry this glass bowl ___.")
        self.assertEqual(by_word["carefully"]["formation"], "care → careful → carefully")
        self.assertEqual(by_word["miscommunication"]["formation"], "communicate → communication → miscommunication")
        for word, q in by_word.items():
            with self.subTest(word=word):
                base = q["base"]
                nodes = self.families[base]
                self.assertEqual(q["relatives"], list(nodes))
                self.assertEqual(q["url"], lesson("family", branch="family-" + base, word=word))
                path = q["formation"].split(" → ")
                self.assertEqual((path[0], path[-1]), (base, word))
                for parent, child in zip(path, path[1:]):
                    self.assertEqual(nodes[child]["parent"], parent)
                    self.assertIn(nodes[child]["note"], q["explanation"])

    def test_invalid_or_revealing_content_is_rejected(self):
        row = next(r for r in self.data["questions"] if r["word"] == "carefully")
        example = self.families["care"]["carefully"]["example"]["en"]
        invalid = ({"word": "care"}, {"word": "missing-word"}, {"skill": "missing"}, {"answer": "carefully"},
                   {"sentence": example}, {"sentence": "Please carry the bowl."},
                   {"sentence": "Read carefully and write carefully."}, {"prompt": "写出 carefully。"},
                   {"hint": "直接写Carefully即可。"}, {"hint2": "请把 careful 和 -ly 接起来。"},
                   {"hint2": row["hint"]}, {"hint": ""})
        for change in invalid:
            with self.subTest(change=change), self.assertRaises(ImproperlyConfigured):
                build_family_questions({**self.data, "questions": [{**row, **change}]})
        for rows in ([], [None], [row, {**row, "sentence": "Open this parcel carefully."}]):
            with self.subTest(rows=rows), self.assertRaises(ImproperlyConfigured):
                build_family_questions({**self.data, "questions": rows})

    def test_original_fill_still_requires_one_target_per_family(self):
        original = json.loads(tree_fill.SOURCE.read_text(encoding="utf-8"))
        replacement = next(r for r in self.data["questions"] if r["word"] == "carefully")
        rows = [r for r in original["questions"] if r["word"] != "rewritten"] + [replacement]
        self.assertEqual(len(rows), len(self.families))
        with self.assertRaisesMessage(ImproperlyConfigured, "每棵家谱应有且仅有一道独立填空"):
            tree_fill.build_fill_questions({**original, "questions": rows})
