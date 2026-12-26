import json
from collections import Counter
from copy import deepcopy
from itertools import permutations

from django.core.exceptions import ImproperlyConfigured
from django.templatetags.static import static
from django.test import SimpleTestCase

from .compounds import compound_url, get_compounds
from .tree_compound_practice import KINDS, SOURCE, build_compound_questions, get_compound_questions


class CompoundPracticeTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.source = json.loads(SOURCE.read_text(encoding="utf-8"))
        cls.course = {w["en"]: w for w in get_compounds()}
        cls.questions = get_compound_questions()

    def test_topics_and_stable_question_ids(self):
        self.assertCountEqual([q["word"] for q in self.questions], self.course.keys())
        for topic in {w["topic"] for w in self.course.values()}:
            kinds = Counter(q["kind"] for q in self.questions if self.course[q["word"]]["topic"] == topic)
            self.assertEqual(kinds, {"picture": 4, "split": 3, "context": 3})
        by_id = {q["id"]: q for q in self.questions}
        self.assertEqual(by_id["picture-sunflower"]["choices"], ["sun", "flower"])
        self.assertEqual(by_id["split-toothbrush"]["answer"], "tooth + brush")
        self.assertIn("swimsuit", by_id["context-raincoat"]["choices"])
        reordered = deepcopy(self.source)
        for kind in KINDS:
            reordered[kind].reverse()
        self.assertEqual({q["id"]: q for q in build_compound_questions(reordered)}, by_id)

    def test_pictures_boundaries_and_contexts_match_course(self):
        examples = {w["example"]["en"] for w in self.course.values()}
        for q in self.questions:
            en, kind, choices = q["word"], q["kind"], q["choices"]
            word = self.course[en]
            parts = [word["left"], word["right"]]
            with self.subTest(question=q["id"]):
                self.assertEqual(q["id"], f"{kind}-{en}")
                self.assertEqual(q["skill"], kind)
                self.assertEqual(q["url"], compound_url(en))
                self.assertEqual(q["image"], static(f"words/compounds/{en}.svg"))
                self.assertIn(word["zh"], q["alt"])
                self.assertNotRegex(q["alt"] + q["hint"] + q["prompt"], "[A-Za-z]")
                self.assertIn(word["zh"], q["explanation"])
                self.assertIn(en, q["explanation"])
                if kind == "picture":
                    self.assertEqual(choices, parts)
                    self.assertEqual(q["target"], "")
                    self.assertEqual(q["speech"], en)
                    self.assertEqual(q["answer"], en)
                    self.assertEqual(sum("".join(order) == en for order in permutations(choices)), 1)
                elif kind == "split":
                    self.assertEqual(q["target"], en)
                    self.assertEqual(q["speech"], en)
                    self.assertEqual(q["answer"], " + ".join(parts))
                    self.assertEqual(len(set(choices)), 3)
                    self.assertEqual(choices.count(q["answer"]), 1)
                    for choice in choices:
                        self.assertEqual(choice.count(" + "), 1)
                        self.assertEqual(choice.replace(" + ", ""), en)
                else:
                    self.assertEqual(q["answer"], en)
                    self.assertEqual(q["target"].count("___"), 1)
                    self.assertEqual(q["speech"], q["target"].replace("___", en))
                    self.assertNotIn(q["speech"], examples)
                    self.assertEqual(len(set(choices)), 3)
                    self.assertEqual(choices.count(en), 1)
                    for choice in choices:
                        self.assertIn(choice, self.course)
                        self.assertNotIn(choice, q["target"].lower())
                        self.assertIn(self.course[choice]["zh"], q["explanation"])

    def test_reject_invalid_compound_exercises(self):
        for edit in (
            lambda data: data.update(schema_version=0),
            lambda data: data.pop("split"),
            lambda data: data["picture"].pop(),
            lambda data: data["picture"].append(data["split"][0]),
            lambda data: data["picture"][0].update(word="flower"),
            lambda data: data["picture"][0].update(hint="答案是 sunflower。"),
            lambda data: data["split"][0].update(cuts=[2, 3]),
            lambda data: data["split"][0].update(cuts=[2, 2]),
            lambda data: data["split"][0].update(cuts=[2, 99]),
            lambda data: data["split"][0].update(cuts=["2", 4]),
            lambda data: data["context"][0].update(distractors=["sunrise", "sunset"]),
            lambda data: data["context"][0].update(distractors=["sun", "sunset"]),
            lambda data: data["context"][0].update(reason=""),
            lambda data: data["context"][0].update(sentence=self.course["sunrise"]["example"]["en"]),
            lambda data: data["context"][0].update(sentence="We saw the sunrise and the sunset."),
        ):
            data = deepcopy(self.source)
            edit(data)
            with self.assertRaises(ImproperlyConfigured):
                build_compound_questions(data)
