import json
from collections import Counter
from copy import deepcopy
from itertools import permutations
from urllib.parse import parse_qsl, urlsplit

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase
from django.urls import reverse

from .compounds import get_compounds
from .families import load_spelling_root
from .morphology import load_morphology_root
from .tree import iter_paths, select_word
from .tree_lessons import lesson_root
from .tree_connections import PRACTICE_KINDS
from .tree_practice import BASE_KINDS, SOURCE, build_questions, get_questions


class TreePracticeTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.data = json.loads(SOURCE.read_text(encoding="utf-8"))
        cls.questions = build_questions(cls.data)
        cls.by_id = {q["id"]: q for q in cls.questions}

    def test_coverage_and_reorder_preserve_question_identity(self):
        combined = get_questions()
        self.assertEqual(len(combined), 3000)
        self.assertEqual(len({q["id"] for q in combined}), 3000)
        self.assertEqual({q["kind"] for q in combined} | {"all"}, PRACTICE_KINDS.keys())
        self.assertEqual(Counter(q["kind"] for q in combined),
                         {"odd": 32, "listen": 32, "build": 56, "meaning": 57, "spell": 80, "form": 100,
                          "homophone": 8, "apply": 100, "picture": 40, "split": 30, "context": 30, "transfer": 120,
                          "fill": 100, "correct": 60, "reading": 90, "recall": 1028, "usage": 1037})
        self.assertEqual({q["id"]: q for q in combined if q["kind"] in BASE_KINDS}, self.by_id)
        reordered = deepcopy(self.data)
        for key in BASE_KINDS:
            reordered[key].reverse()
        self.assertEqual({q["id"]: q for q in build_questions(reordered)}, self.by_id)

    def test_each_family_has_a_question_in_the_right_activity(self):
        spelling = load_spelling_root()["children"]
        endings = {w["en"]: g["id"] for g in spelling for w in g["words"]}
        self.assertCountEqual([endings[r["word"]] for r in self.data["spell"]], [g["id"] for g in spelling])
        families = [f for c in load_morphology_root()["children"] for f in c["children"]]
        entries = {w["morph_id"]: g["id"] for g in families for w in g["words"]}
        self.assertEqual({entries[r["entry"]] for r in self.data["build"] + self.data["meaning"]},
                         {g["id"] for g in families})
        trees = lesson_root("family")["children"]
        relatives = {w["en"]: t["id"] for t in trees for w in t["words"]}
        for kind in ("form", "apply"):
            self.assertCountEqual([relatives[r["word"]] for r in self.data[kind]], [t["id"] for t in trees])

    def test_new_scenarios_explain_the_other_three_options(self):
        for row in self.data["apply"][5:]:
            for other in row["distractors"]:
                self.assertRegex(row["reason"], rf"(?<![A-Za-z]){other}(?![A-Za-z])", row["word"])
        data = deepcopy(self.data)
        data["apply"].pop()
        with self.assertRaisesMessage(ImproperlyConfigured, "每棵家谱"):
            build_questions(data)

    def test_answers_and_prompts_match_each_exercise(self):
        for q in self.questions:
            with self.subTest(question=q["id"]):
                for key in ("prompt", "hint", "explanation"):
                    self.assertRegex(q[key], "[一-鿿]")
                kind, choices, answer = q["kind"], q["choices"], q["answer"]
                self.assertEqual(q["id"], f"{kind}-{q['word']}")
                self.assertEqual(len(choices), len(set(choices)))
                if kind == "spell":
                    self.assertEqual(choices, [])
                    self.assertIn(f"首字母是 {answer[0]}，共 {len(answer)} 个字母", q["prompt"])
                    self.assertNotIn(answer, q["prompt"])
                elif kind == "build":
                    self.assertEqual(sum("".join(p) == answer for p in permutations(choices)), 1)
                else:
                    self.assertEqual(choices.count(answer), 1)
                if kind in {"form", "homophone", "apply"}:
                    self.assertEqual(q["target"].count("___"), 1)
                    self.assertEqual(q["target"].replace("___", answer), q["speech"])
                elif kind == "meaning":
                    self.assertEqual(q["target"], q["speech"])
                    self.assertIn(" + ", q["explanation"])
                else:
                    self.assertEqual(q["target"], "")
                    self.assertEqual(q["speech"], answer)

    def test_all_links_reopen_the_exact_source_word_or_entry(self):
        roots = [load_spelling_root(), load_morphology_root(), lesson_root("contrast"), lesson_root("family")]
        paths = {r["key"]: {p[-1]["id"]: p for p in iter_paths([r])} for r in roots}
        compounds = {w["en"]: w for w in get_compounds()}
        for q in get_questions():
            with self.subTest(question=q["id"]):
                url = urlsplit(q["url"])
                self.assertEqual((url.scheme, url.netloc, url.path), ("", "", reverse("words-tree")))
                params = dict(parse_qsl(url.query))
                if params["root"] == "compound":
                    self.assertEqual(url.fragment, "tree-workspace")
                    self.assertEqual(params["word"], q["word"])
                    self.assertEqual(q["ipa"], compounds[q["word"]]["ipa"])
                    continue
                self.assertEqual(url.fragment, "tree-panel")
                path, card = select_word(paths[params["root"]], params.get("branch"), params.get("word"),
                                         params.get("entry"))
                self.assertEqual(card["en"], q["word"])
                self.assertEqual(q["ipa"], card["ipa"])
                if "branch" in params:
                    self.assertEqual(path[-1]["id"], params["branch"])
                if q["kind"] in {"listen", "homophone"}:
                    self.assertEqual(q["choices"], [w["en"] for w in path[-1]["words"]])
                if q["kind"] == "listen":
                    self.assertIn(card["zh"], q["hint"])
                if q["kind"] == "meaning":
                    self.assertEqual(q["answer"], card["zh"])
                if q["kind"] in {"meaning", "build"}:
                    self.assertEqual(card["morph_id"], params["entry"])
                if q["kind"] == "form":
                    self.assertEqual(q["speech"], card["example"]["en"])
                if q["kind"] in {"homophone", "apply"}:
                    self.assertNotEqual(q["speech"], card["example"]["en"])
                if q["kind"] == "apply":
                    self.assertTrue(set(q["choices"]) <= {w["en"] for w in path[-1]["words"]})
                    self.assertIn(card["note"], q["explanation"])

    def test_odd_one_out_distinguishes_letters_from_sounds(self):
        self.assertIn("字母", self.by_id["odd-kite"]["prompt"])
        self.assertEqual(set(self.by_id["odd-kite"]["choices"]), {"light", "night", "bright", "kite"})
        self.assertIn("押韵", self.by_id["odd-cow"]["prompt"])
        self.assertIn("/ɪn/", self.by_id["odd-pine"]["explanation"])
        self.assertIn("/aɪn/", self.by_id["odd-pine"]["explanation"])

    def test_listening_covers_each_distinct_sound_pair_once(self):
        pairs = [lesson for lesson in lesson_root("contrast")["children"] if lesson["kind"] != "homophone"]
        expected = {tuple(w["en"] for w in pair["words"]) for pair in pairs}
        self.assertEqual(expected, {tuple(q["choices"]) for q in self.questions if q["kind"] == "listen"})

    def test_homophones_and_applications_separate_question_text_from_complete_audio(self):
        pairs = [lesson for lesson in lesson_root("contrast")["children"] if lesson["kind"] == "homophone"]
        self.assertCountEqual([tuple(w["en"] for w in pair["words"]) for pair in pairs],
                              [tuple(q["choices"]) for q in self.questions if q["kind"] == "homophone"])
        blanks = [q for q in self.questions if q["kind"] in {"homophone", "apply"}]
        self.assertEqual(len({q["speech"] for q in blanks}), 108)
        for q in blanks:
            with self.subTest(question=q["id"]):
                self.assertEqual(len(q["choices"]), 2 if q["kind"] == "homophone" else 4)
                for word in q["choices"]:
                    self.assertNotRegex(q["target"].lower(), rf"\b{word}\b")
                self.assertNotRegex(q["prompt"] + q["hint"], rf"\b{q['answer']}\b")
        self.assertEqual(self.by_id["homophone-write"]["speech"], "Use this pencil to write your name.")
        self.assertIn("will ___", self.by_id["apply-rewrite"]["target"])
        self.assertIn("双写", self.by_id["apply-runners"]["explanation"])
        self.assertIn("y 变 i", self.by_id["apply-unhappily"]["explanation"])

    def test_build_includes_changes_and_more_than_two_segments(self):
        self.assertEqual(self.by_id["build-reusable"]["choices"], ["re", "us", "able"])
        self.assertIn("去掉", self.by_id["build-reusable"]["explanation"])
        self.assertIn("双写", self.by_id["build-runner"]["explanation"])
        self.assertIn("变成 i", self.by_id["build-happiness"]["explanation"])
        counts = Counter(len(q["choices"]) for q in self.questions if q["kind"] == "build")
        self.assertEqual(counts, {2: 18, 3: 36, 4: 2})

    def test_rejects_unknown_reference_ambiguity_and_answer_leaks(self):
        for kind, change in [
            ("odd", {"group": ["cat", "cat", "mat"]}),
            ("odd", {"group": ["cat", "hat", "cake"]}),
            ("odd", {"word": "bat"}),
            ("odd", {"rule": "rhyme", "group": ["hair", "pair", "chair"], "word": "care"}),
            ("odd", {"rule": "rhyme", "word": "castle"}),
            ("listen", {"pair": "right-write", "word": "write"}),
            ("listen", {"word": "cake"}),
            ("build", {"entry": "not-a-word"}),
            ("build", {"hint": "动词 untie 读一读。"}),
            ("meaning", {"distractors": ["预先观看；预览", "提前离开"]}),
            ("meaning", {"hint": "<script>坏提示</script>"}),
            ("spell", {"peer": "cat"}),
            ("spell", {"peer": "cake"}),
            ("spell", {"clue": "这只猫叫 cat。"}),
            ("form", {"distractors": ["careful", "slowly"]}),
            ("form", {"distractors": ["careful", "help"]}),
            ("form", {"hint": ""}),
            ("homophone", {"pair": "write-wrist"}),
            ("homophone", {"sentence": "Please write right here."}),
            ("homophone", {"sentence": "Please write and write."}),
            ("homophone", {"sentence": "Please use your pencil."}),
            ("homophone", {"prompt": "请填写 write。"}),
            ("apply", {"sentence": "Mina will rewrite the 结局."}),
            ("apply", {"distractors": ["written", "writer", "rewritten"]}),
            ("apply", {"distractors": ["runner", "writer", "rewritten"]}),
            ("apply", {"hint": "答案是 rewrite。"}),
            ("apply", {"reason": ""}),
        ]:
            with self.subTest(kind=kind, change=change):
                data = deepcopy(self.data)
                data[kind][0].update(change)
                with self.assertRaises(ImproperlyConfigured):
                    build_questions(data)

    def test_rejects_missing_kinds_and_duplicate_questions(self):
        for change in (lambda d: d.pop("odd"), lambda d: d.update(spell=[]),
                       lambda d: d["form"].append(d["form"][0])):
            data = deepcopy(self.data)
            change(data)
            with self.assertRaises(ImproperlyConfigured):
                build_questions(data)
