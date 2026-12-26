import json
from collections import Counter
from copy import deepcopy
from urllib.parse import parse_qsl, urlsplit

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from .compounds import compound_url, get_compounds
from .families import load_spelling_root
from .morphology import load_morphology_root
from .tree import iter_paths, select_word
from .tree_lessons import lesson_root
from .tree_practice import get_questions
from .tree_transfer_extra import SOURCE, build_extra_questions, get_extra_questions


class ExtraTransferTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.data = json.loads(SOURCE.read_text(encoding="utf-8"))
        cls.previous = get_questions()[:875]
        cls.questions = get_extra_questions(cls.previous)

    def test_coverage_and_order_independent_identity(self):
        self.assertEqual(Counter(g["topic"] for g in self.data["groups"]),
                         {"spelling": 8, "compound": 6, "irregular": 5, "root": 5, "chain": 3, "fill": 3})
        self.assertEqual(Counter(q["transfer_mode"] for q in self.questions),
                         {"spell": 20, "fill": 6, "sentence": 18, "meaning": 10, "split": 6})
        self.assertEqual(get_questions()[875:935], self.questions)
        self.assertEqual(len({q["id"] for q in self.previous + self.questions}), 935)
        changed = deepcopy(self.data)
        changed["groups"].reverse()
        for group in changed["groups"]:
            group["questions"].reverse()
        self.assertCountEqual(build_extra_questions(changed, self.previous), self.questions)

    def test_each_original_leads_to_two_new_words_and_only_one_group(self):
        previous = {q["id"]: q for q in self.previous}
        used = {qid for q in self.previous if q["kind"] == "transfer" for qid in q["origins"]}
        kinds = Counter()
        for group in self.data["groups"]:
            pair = [q for q in self.questions if q["group"] == group["id"]]
            self.assertEqual(len(pair), 2)
            for key in group["origins"]:
                self.assertNotIn(key, used)
                used.add(key)
                source = previous[key]
                kinds[source["kind"]] += 1
                for q in pair:
                    self.assertEqual(q["origins"], group["origins"])
                    self.assertNotEqual(q["word"], source["word"])
                    self.assertEqual(q["skill"], source["skill"])
        self.assertEqual(len(used), 258)
        self.assertEqual((kinds["fill"], kinds["correct"], kinds["reading"]), (15, 9, 12))

    def test_original_cards_answer_types_and_speech(self):
        roots = [load_spelling_root(), lesson_root("family"), load_morphology_root()]
        paths = {root["id"]: {p[-1]["id"]: p for p in iter_paths([root])} for root in roots}
        compounds = {w["en"]: w for w in get_compounds()}
        for q in self.questions:
            word, mode = q["word"], q["transfer_mode"]
            with self.subTest(word=word):
                self.assertEqual(q["kind"], "transfer")
                self.assertEqual(q["id"], "transfer-" + word)
                self.assertNotIn("image", q)
                params = dict(parse_qsl(urlsplit(q["url"]).query))
                if params["root"] == "compound":
                    self.assertEqual(q["url"], compound_url(word))
                    card = compounds[word]
                else:
                    path, card = select_word(paths[params["root"]], params.get("branch"),
                                             params.get("word"), params.get("entry"))
                    self.assertEqual(card["en"], word)
                if mode in ("spell", "fill"):
                    self.assertEqual(q["choices"], [])
                else:
                    self.assertEqual(len(set(q["choices"])), 3)
                    self.assertEqual(q["choices"].count(q["answer"]), 1)
                if mode == "split":
                    self.assertEqual(q["answer"], card["left"] + " + " + card["right"])
                elif mode == "meaning":
                    self.assertEqual(q["answer"], card["zh"])
                    self.assertEqual(params["entry"], card["morph_id"])
                else:
                    self.assertEqual(q["answer"], word)
                if mode == "fill":
                    self.assertEqual(params["branch"], "family-" + q["base"])
                    self.assertEqual(q["relatives"], [node["en"] for node in path[-1]["words"]])
                if mode in ("sentence", "fill"):
                    self.assertEqual(q["target"].count("___"), 1)
                    self.assertEqual(q["target"].replace("___", word), q["speech"])
                    self.assertNotEqual(q["speech"], card["example"]["en"])
                else:
                    self.assertEqual(q["target"], "" if mode == "spell" else word)
                    self.assertEqual(q["speech"], word)

    def test_reject_duplicate_and_unrelated_sources(self):
        for key, change in (
            ("rime-at", {"id": "double-ing"}), ("rime-at", {"origins": []}),
            ("rime-at", {"origins": ["spell-fan"]}), ("rime-at", {"origins": ["spell-cat"] * 2}),
            ("fill-weather", {"origins": ["fill-happily", "build-happiness"]}),
            ("fill-quality", {"origins": ["transfer-quietness"]}),
            ("fill-quality", {"origins": ["fill-joyfully"]}),
            ("root-measure", {"origins": ["meaning-thermometer"]}),
            ("root-measure", {"contrast": "这里没有放入例词。"}),
            ("past-short", {"title": "提示答案KNEW"}),
        ):
            with self.subTest(key=key, change=change), self.assertRaises(ImproperlyConfigured):
                data = deepcopy(self.data)
                next(g for g in data["groups"] if g["id"] == key).update(change)
                build_extra_questions(data, self.previous)

    def test_reject_wrong_forms_reused_sentences_and_answer_leaks(self):
        for target, change in (
            ("hat", {"word": "cat"}), ("hat", {"peer": "fan"}), ("hat", {"word": "night"}),
            ("mice", {"from": "mice"}), ("mice", {"from": "foot"}), ("feet", {"from": "mouse"}),
            ("moonlight", {"cuts": [3, 4]}),
            ("telephone", {"hint": "用电话打给朋友。"}), ("telephone", {"entry": "root-phon-telephone"}),
            ("notebook", {"distractors": ["missing", "bookmark"]}), ("knew", {"reason": "另一题写 led。"}),
            ("knew", {"sentence": "Before the bell, I knew and knew."}),
            ("carefully", {"word": "careful"}), ("kindness", {"hint": "答案是kindness。"}),
            ("kindness", {"sentence": "We all thanked her."}),
            ("rainier", {"sentence": next(q["speech"] for q in self.previous if q["id"] == "form-rainier")}),
        ):
            with self.subTest(target=target, change=change), self.assertRaises(ImproperlyConfigured):
                data = deepcopy(self.data)
                row = next(r for g in data["groups"] for r in g["questions"] if r.get("word") == target
                           or r.get("entry", "").endswith("-" + target))
                row.update(change)
                build_extra_questions(data, self.previous)
