import json
import re
from collections import Counter
from copy import deepcopy
from xml.etree import ElementTree

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.templatetags.static import static
from django.test import SimpleTestCase

from .compounds import compound_url, get_compounds
from .morphology import load_data
from .tree_practice import lesson
from .tree_recall_clues import SOURCE, build_clue_questions, get_clue_questions
from .tree_review import mark_answer
from .tree_skills import SKILLS


class RecallClueTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.data = json.loads(SOURCE.read_text(encoding="utf-8"))
        cls.questions = get_clue_questions()

    def test_coverage_and_stable_identity(self):
        self.assertEqual(Counter(q["recall_mode"] for q in self.questions), {"image": 61, "definition": 64})
        self.assertEqual(len({q["word"] for q in self.questions}), 125)
        changed = deepcopy(self.data)
        for mode in ("image", "definition"):
            changed[mode].reverse()
        self.assertCountEqual(build_clue_questions(changed), self.questions)

    def test_write_the_whole_word_without_showing_it_before_submission(self):
        for q in self.questions:
            en = q["word"]
            with self.subTest(word=en):
                self.assertEqual((q["kind"], q["id"], q["choices"], q["target"]), ("recall", "recall-" + en, [], ""))
                self.assertEqual((q["speech"], q["answer"]), (en, en))
                self.assertIn(q["skill"], SKILLS)
                self.assertIn(f"以 {en[0]} 开头，共 {len(en)} 个字母", q["prompt"])
                for clue in (q["prompt"], q["hint"], q.get("alt", "")):
                    self.assertNotIn(en, re.sub("[^a-z]", "", clue.lower()))
                self.assertEqual(mark_answer(q, " " + en.upper() + " "), (en, True))
                self.assertEqual(mark_answer(q, en[:-1]), (en[:-1], False))

    def test_illustrations_and_explanations_match_compound_cards(self):
        cards = {w["en"]: w for w in get_compounds()}
        for q in self.questions:
            if q["recall_mode"] != "image":
                continue
            en = q["word"]
            with self.subTest(word=en):
                w = cards[en]
                self.assertEqual(q["url"], compound_url(en))
                self.assertEqual(q["skill"], "picture")
                self.assertEqual(q["alt"], w["zh"] + "插图")
                path = f"words/compounds/{en}.svg"
                self.assertEqual(q["image"], static(path))
                svg = ElementTree.parse(settings.BASE_DIR / "static" / path)
                self.assertNotIn(en, "".join(svg.getroot().itertext()).lower())
                self.assertIn(w["zh"], q["prompt"])
                for part in ("left", "right", "note"):
                    self.assertIn(w[part], q["explanation"])

    def test_definitions_keep_the_selected_morphology_entry(self):
        cards = {w["id"]: w for category in load_data()["categories"]
                 for family in category["families"] for w in family["words"]}
        definitions = {q["word"]: q for q in self.questions if q["recall_mode"] == "definition"}
        for row in self.data["definition"]:
            w = cards[row["entry"]]
            with self.subTest(entry=w["id"]):
                q = definitions[w["en"]]
                self.assertNotIn("image", q)
                self.assertNotIn("alt", q)
                self.assertEqual(q["url"], lesson("morphology", entry=w["id"]))
                self.assertIn(w["zh"], q["prompt"])
                self.assertIn(w["build"], q["explanation"])
                self.assertIn(w["note"], q["explanation"])

    def test_invalid_or_revealing_clues_fail_before_use(self):
        first = self.data["image"][0]["word"]
        for change in (
            {"word": "no-such-card"}, {"word": self.data["image"][1]["word"]},
            {"hint": "看一看 " + " + ".join(first.upper())}, {"clue": f"写出 {first.title()}。"},
            {"clue": self.data["image"][1]["clue"]}, {"clue": "<b>地点</b>"}, {"answer": first},
        ):
            with self.subTest(change=change):
                changed = deepcopy(self.data)
                changed["image"][0].update(change)
                with self.assertRaises(ImproperlyConfigured):
                    build_clue_questions(changed)
        changed = deepcopy(self.data)
        changed["definition"][0]["entry"] = "missing-entry"
        with self.assertRaises(ImproperlyConfigured):
            build_clue_questions(changed)
