from collections import Counter
from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from .pedigrees import load_data, validate


class PedigreeDataTests(SimpleTestCase):
    def test_course_coverage_and_links(self):
        trees = load_data()["trees"]
        self.assertEqual(len(trees), 100)
        self.assertEqual(sorted(Counter(tree["topic"] for tree in trees).values()), [10] * 10)
        self.assertEqual(trees[0]["id"], "care")
        self.assertTrue({"play", "help", "use", "act", "happy", "write", "read"} <= {t["id"] for t in trees})
        words = {node["en"]: node for tree in trees for node in tree["nodes"]}
        self.assertEqual(len(words), 614)
        self.assertEqual(len({n["example"]["en"] for n in words.values()}), len(words))
        self.assertEqual(words["read"]["speech"], "reed")
        for word, ipa in {"read": "/riːd/", "use": "/juːz/", "lead": "/liːd/", "led": "/led/"}.items():
            self.assertEqual(words[word]["ipa"], ipa)
        for tree in trees:
            with self.subTest(root=tree["id"]):
                self.assertTrue(any(n["parent"] not in ("", tree["id"]) for n in tree["nodes"]))

    def test_parentage_tracks_each_intermediate_word(self):
        links = {t["id"]: {n["en"]: n["parent"] for n in t["nodes"]} for t in load_data()["trees"]}
        self.assertEqual(links["care"], {
            "care": "", "careful": "care", "careless": "care",
            "carefully": "careful", "carefulness": "careful",
            "carelessly": "careless", "carelessness": "careless",
        })
        self.assertEqual(links["act"]["activity"], "active")
        self.assertEqual(links["happy"]["unhappiness"], "unhappy")
        self.assertEqual(links["use"]["reusable"], "reuse")

    def test_requires_a_full_pronunciation_on_roots_and_derivatives(self):
        for index in (0, 1):
            for invalid in (None, "", "//", "/ˈ/", "keə", "/ k e ə /", "/qaq/", "/关心/"):
                with self.subTest(index=index, ipa=invalid):
                    data = deepcopy(load_data())
                    node = data["trees"][0]["nodes"][index]
                    if invalid is None:
                        del node["ipa"]
                    else:
                        node["ipa"] = invalid
                    with self.assertRaisesMessage(ImproperlyConfigured, node["en"] + " 的英式音标"):
                        validate(data)

    def test_rejects_bad_links_and_overdeep_paths(self):
        for index, parent in ((0, "care"), (1, "carefully"), (1, "careful"), (2, "help"),
                              (2, []), (3, "carefully")):
            with self.subTest(index=index, parent=parent):
                data = deepcopy(load_data())
                data["trees"][0]["nodes"][index]["parent"] = parent
                with self.assertRaises(ImproperlyConfigured):
                    validate(data)

    def test_rejects_duplicate_words_and_ambiguous_examples(self):
        for change in ({"en": "care"}, {"zh": "careful"}, {"pos": ""}, {"speech": "<voice>"},
                       {"example": {"en": "We work carefully.", "zh": "我们认真工作。"}},
                       {"example": {"en": "Careful, be careful!", "zh": "当心，当心！"}},
                       {"example": {"en": "Be careful!", "zh": ""}}):
            with self.subTest(change=change):
                data = deepcopy(load_data())
                data["trees"][0]["nodes"][1].update(change)
                with self.assertRaises(ImproperlyConfigured):
                    validate(data)

    def test_rejects_incomplete_or_incorrect_change_marks(self):
        for change in [None, 'happ[ly]', 'happ[i]ly', 'happily', 'happ[]ily']:
            with self.subTest(change=change):
                data = deepcopy(load_data())
                node = next(n for t in data['trees'] for n in t['nodes'] if n['en'] == 'happily')
                if change is None:
                    node.pop('changes')
                else:
                    node['changes'] = change
                with self.assertRaises(ImproperlyConfigured):
                    validate(data)
