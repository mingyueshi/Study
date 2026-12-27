import json
import re
from collections import Counter
from urllib.parse import parse_qs, urlsplit
from xml.etree import ElementTree

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from .tree_mastery import ASSISTED_FORMATS, word_key
from .tree_practice import answer_mode, get_questions, lesson
from .tree_recall_extra import SOURCE, build_extra_recall_questions, get_extra_recall_questions
from .tree_review import mark_answer


def sense(q):
    return word_key(q["word"], parse_qs(urlsplit(q["url"]).query)["root"][0])


class ExtraRecallTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.data = json.loads(SOURCE.read_text(encoding="utf-8"))
        cls.questions = get_extra_recall_questions()
        cls.previous = [q for q in get_questions() if q["kind"] not in ("recall", "usage")]

    def test_exactly_the_senses_with_only_blocks_or_corrections(self):
        supported = {sense(q) for q in self.previous if answer_mode(q) in ASSISTED_FORMATS}
        independent = {sense(q) for q in self.previous if answer_mode(q) not in ASSISTED_FORMATS}
        self.assertCountEqual(map(sense, self.questions), supported - independent)
        counts = Counter(q["recall_mode"] for q in self.questions)
        self.assertEqual(counts, {"image": 30, "definition": 39, "family": 10})
        reordered = {**self.data, **{mode: self.data[mode][::-1] for mode in counts}}
        self.assertCountEqual(build_extra_recall_questions(reordered), self.questions)

    def test_hints_grading_and_identity(self):
        for q in self.questions:
            en = q["word"]
            with self.subTest(word=en):
                self.assertEqual((q["id"], q["kind"], q["answer"], q["choices"]), ("recall-" + en, "recall", en, []))
                self.assertNotEqual(q["hint"], q["hint2"])
                shown = "".join(q.get(key, "") for key in ("prompt", "target", "hint", "hint2", "alt"))
                self.assertNotIn(en, re.sub("[^a-z]", "", shown.casefold()))
                self.assertEqual(mark_answer(q, " " + en.upper() + " "), (en, True))
                self.assertEqual(mark_answer(q, en[:-1]), (en[:-1], False))
                originals = [o for o in self.previous if o["word"] == en]
                for original in originals:
                    self.assertEqual(q["skill"], original["skill"])
                    self.assertNotIn(original["hint"], (q["hint"], q["hint2"]))
                    self.assertNotEqual(q["prompt"], original["prompt"])

    def test_two_hints_and_original_cards_for_images_and_definitions(self):
        originals = {q["word"]: q for q in self.previous if q["kind"] in ("picture", "build")}
        for q in self.questions:
            if q["recall_mode"] == "family":
                continue
            en = q["word"]
            with self.subTest(word=en):
                self.assertNotIn("formation", q)
                self.assertEqual((answer_mode(q), q["target"], q["speech"]), ("spell", "", en))
                self.assertEqual(q["url"], originals[en]["url"])
                self.assertIn(en, q["explanation"])
                if q["recall_mode"] == "image":
                    self.assertEqual(q["image"], originals[en]["image"])
                    self.assertEqual(q["alt"], originals[en]["alt"])
                    svg = ElementTree.parse(settings.BASE_DIR / "static" / "words" / "compounds" / f"{en}.svg")
                    self.assertNotIn(en, "".join(svg.getroot().itertext()).lower())

    def test_family_sentences_use_the_exact_node_and_formation_hint(self):
        for q in self.questions:
            if q["recall_mode"] != "family":
                continue
            en, base = q["word"], q["base"]
            with self.subTest(word=en):
                self.assertEqual(answer_mode(q), "fill")
                self.assertEqual(q["target"].count("___"), 1)
                self.assertEqual(q["target"].replace("___", en), q["speech"])
                self.assertEqual(q["formation"], base + " → " + en)
                self.assertEqual(q["url"], lesson("family", branch="family-" + base, word=en))
                self.assertEqual(mark_answer(q, base), (base, False))

    def test_missing_repeated_or_revealing_second_hint_is_rejected(self):
        row = next(r for r in self.data["image"] if r["word"] == "airplane")
        for change in ({"hint2": ""}, {"hint2": row["hint"]}, {"hint2": row["clue"]},
                       {"hint2": "拼出 AIR + PLANE。"}, {"hint2": "请写 <b>单词</b>。"},
                       {"hint": "先写 air。", "hint2": "再写 plane。"}, {"hint": "接上 irplane。"}):
            with self.subTest(change=change), self.assertRaises(ImproperlyConfigured):
                build_extra_recall_questions({**self.data, "image": [{**row, **change}]})
        missing = {key: value for key, value in row.items() if key != "hint2"}
        for change in ({"schema_version": True}, {"image": [missing]}, {"image": [row, row]},
                       {"definition": []}, {"family": []}, {"unknown": []}):
            with self.subTest(change=change), self.assertRaises(ImproperlyConfigured):
                build_extra_recall_questions({**self.data, **change})
