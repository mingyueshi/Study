import json
from collections import Counter, defaultdict
from copy import deepcopy
from urllib.parse import parse_qsl, urlsplit

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from . import tree_practice, tree_transfer
from .tree import iter_paths, select_word
from .tree_lessons import lesson_root


class TreeTransferTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.base = tree_practice.build_questions(json.loads(tree_practice.SOURCE.read_text(encoding="utf-8")))
        cls.data = json.loads(tree_transfer.SOURCE.read_text(encoding="utf-8"))
        cls.questions = tree_transfer.get_transfer_questions(cls.base)
        cls.groups = defaultdict(list)
        for q in cls.questions:
            cls.groups[q["group"]].append(q)

    def test_coverage_and_stable_ids(self):
        self.assertEqual(len(self.groups), 30)
        self.assertEqual(len({q["group_title"] for q in self.questions}), 30)
        self.assertEqual(len({q["id"] for q in self.questions}), 60)
        self.assertEqual(Counter(q["transfer_mode"] for q in self.questions), {"listen": 4, "sentence": 56})
        self.assertEqual({q["skill"] for q in self.questions},
                         {"double", "y-i", "drop-e", "negative", "suffix", "form", "plural", "long-short", "homophone"})
        changed = deepcopy(self.data)
        changed["groups"].reverse()
        for group in changed["groups"]:
            group["questions"].reverse()
        self.assertCountEqual(tree_transfer.build_transfer_questions(changed, self.base), self.questions)

    def test_correction_links_to_two_new_words_with_the_same_skill(self):
        by_id = {q["id"]: q for q in self.base}
        family = {w["en"]: t["id"] for t in lesson_root("family")["children"] for w in t["words"]}
        linked = set()
        for a, b in self.groups.values():
            self.assertEqual(a["origins"], b["origins"])
            self.assertEqual(a["contrast"], b["contrast"])
            self.assertTrue(a["origins"])
            self.assertTrue(linked.isdisjoint(a["origins"]))
            linked.update(a["origins"])
            for q, other in ((a, b), (b, a)):
                answer = rf"(?i)(?<![a-z]){q['word']}(?![a-z])"
                self.assertRegex(q["contrast"], answer)
                for field in ("group_title", "hint", "target", "prompt"):
                    self.assertNotRegex(q[field], answer)
                self.assertNotRegex(other["explanation"], answer)
                self.assertNotIn(q["word"], other["choices"])
                for qid in q["origins"]:
                    original = by_id[qid]
                    self.assertEqual(q["skill"], original["skill"])
                    if q["skill"] in ("homophone", "long-short"):
                        self.assertTrue(set(q["choices"]).isdisjoint(original["choices"]))
                    else:
                        self.assertNotEqual(family[q["word"]], family.get(original["word"]))
        self.assertGreaterEqual(len(linked), 181)
        self.assertIn("apply-hoping", linked)
        pair = [q for q in self.questions if "form-planning" in q["origins"]]
        self.assertCountEqual([q["answer"] for q in pair], ["running", "swimming"])
        for example in ("plan → planning", "walk → walking", "write → writing"):
            self.assertIn(example, pair[0]["contrast"])

    def test_audio_answers_and_deep_links_reopen_exact_cards(self):
        paths = {key: {p[-1]["id"]: p for p in iter_paths([lesson_root(key)])} for key in ("family", "contrast")}
        for q in self.questions:
            with self.subTest(question=q["id"]):
                self.assertEqual(q["id"], "transfer-" + q["word"])
                self.assertEqual(q["word"], q["answer"])
                self.assertEqual(q["choices"].count(q["answer"]), 1)
                params = dict(parse_qsl(urlsplit(q["url"]).query))
                path, card = select_word(paths[params["root"]], params["branch"], params["word"], None)
                self.assertEqual(card["en"], q["word"])
                self.assertEqual(path[-1]["id"], params["branch"])
                if q["transfer_mode"] == "listen":
                    self.assertEqual(q["skill"], "long-short")
                    self.assertEqual(q["target"], "")
                    self.assertEqual(q["speech"], q["word"])
                    self.assertIn(card["zh"], q["hint"])
                else:
                    self.assertEqual(q["target"].count("___"), 1)
                    self.assertEqual(q["target"].replace("___", q["word"]), q["speech"])
                    self.assertNotEqual(q["speech"], card["example"]["en"])
                if params["root"] == "contrast":
                    words = path[-1]["words"]
                    self.assertCountEqual(q["choices"], [w["en"] for w in words])
                    self.assertEqual(words[0]["ipa"] == words[1]["ipa"], q["skill"] == "homophone")

    def test_rejects_duplicate_or_unrelated_origins_and_bad_comparisons(self):
        for change in ({"id": "double-limit"}, {"origins": []}, {"origins": ["form-missing"]},
                       {"origins": ["form-running"]}, {"origins": ["form-carefully"]}, {"origins": ["build-runner"]},
                       {"origins": ["transfer-running"]}, {"contrast": "没有例词。"},
                       {"title": "直接选running"}, {"questions": []}):
            with self.subTest(change=change), self.assertRaises(ImproperlyConfigured):
                data = deepcopy(self.data)
                group = next(g for g in data["groups"] if g["id"] == "double-ing")
                group.update(change)
                tree_transfer.build_transfer_questions(data, self.base)

    def test_rejects_malformed_clues_duplicate_options_and_mixed_up_sounds(self):
        for word, change in (
            ("running", {"distractors": ["running"]}), ("running", {"distractors": ["happy"]}),
            ("running", {"misspelling": "runner"}), ("running", {"sentence": "Try running or run."}),
            ("running", {"hint": "答案是running。"}), ("running", {"reason": ""}),
            ("running", {"reason": "泄露另一题的 swimming。"}),
            ("full", {"pair": "right-write", "word": "right"}), ("pool", {"pair": "bed-bad", "word": "bed"}),
            ("right", {"pair": "ship-sheep", "word": "ship"}), ("night", {"pair": "sun-son"}),
        ):
            with self.subTest(word=word, change=change), self.assertRaises(ImproperlyConfigured):
                data = deepcopy(self.data)
                row = next(r for g in data["groups"] for r in g["questions"] if r["word"] == word)
                row.update(change)
                tree_transfer.build_transfer_questions(data, self.base)
