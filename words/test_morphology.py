from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase

from .morphology import load_data, load_morphology_root, validate
from .tree import iter_words


class MorphologyDataTests(SimpleTestCase):
    def test_families_have_traceable_examples_and_stable_ids(self):
        root = load_morphology_root()
        words = list(iter_words([root]))
        self.assertEqual(root["family_count"], 105)
        self.assertEqual([(c["id"], len(c["children"]), c["total"]) for c in root["children"]],
                         [("morph-prefix", 25, 125), ("morph-suffix", 30, 150), ("morph-root", 50, 250)])
        self.assertEqual(root["total"], 525)
        self.assertEqual(len({word["morph_id"] for word in words}), 525)
        self.assertEqual(len({word["en"] for word in words}), 503)
        self.assertEqual(len({word["example"]["en"] for word in words}), 525)
        self.assertTrue(all(word["sources"] for word in words))

    def test_rejects_broken_spelling_focus_reference_and_example(self):
        changes = [
            lambda data: data.update(schema_version=2),
            lambda data: data["categories"][0].update(id=[]),
            lambda data: data["sources"][0].update(url="javascript:alert(1)"),
            lambda data: data["categories"][0]["families"][0].update(sources=["missing"]),
            lambda data: data["categories"][0]["families"][0]["words"][0].update(id="unstable"),
            lambda data: data["categories"][0]["families"][0]["words"][0].pop("ipa"),
            lambda data: data["categories"][0]["families"][0]["words"][0].update(ipa="/中文/"),
            lambda data: data["categories"][0]["families"][0]["words"][0]["parts"][0].update(text="xx"),
            lambda data: data["categories"][0]["families"][0]["words"][0]["parts"][0].update(kind="suffix"),
            lambda data: data["categories"][0]["families"][0]["words"][0]["parts"][0].update(kind=[]),
            lambda data: data["categories"][0]["families"][0]["words"][0]["example"].update(en="A different word."),
            lambda data: data["categories"][0]["families"][0]["words"][0].update(note='<script>bad</script>'),
        ]
        for change in changes:
            with self.subTest(change=change):
                data = deepcopy(load_data())
                change(data)
                with self.assertRaises(ImproperlyConfigured):
                    validate(data)

    def test_spelling_changes_and_multiple_family_membership_are_explicit(self):
        words = {word["morph_id"]: word for word in iter_words([load_morphology_root()])}
        self.assertEqual([part["text"] for part in words["suffix-ion-action"]["parts"]], ["act", "ion"])
        self.assertIn("y", words["suffix-ness-happiness"]["note"])
        self.assertIn("双写", words["suffix-er-runner"]["note"])
        self.assertEqual(words["root-phon-telephone"]["family_form"], "phon／phone")
        self.assertEqual(words["root-tele-telephone"]["family_form"], "tele-")
        self.assertEqual([part["text"] for part in words["root-phon-telephone"]["parts"] if part["focus"]], ["phone"])
        self.assertEqual([part["text"] for part in words["root-tele-telephone"]["parts"] if part["focus"]], ["tele"])

    def test_new_families_distinguish_spelling_changes_and_combining_forms(self):
        words = {word["morph_id"]: word for word in iter_words([load_morphology_root()])}
        self.assertIn("双写", words["suffix-y-sunny"]["note"])
        self.assertEqual([part["text"] for part in words["suffix-er-driver"]["parts"]], ["driv", "er"])
        for entry, expected in (
            ("suffix-y-sunny", "y"),
            ("root-graph-biography", "graphy"),
            ("root-micro-microscope", "micro"),
            ("root-scope-microscope", "scope"),
            ("prefix-bi-biped", "bi"),
            ("root-ped-biped", "ped"),
            ("suffix-ise-crystallise", "ise"),
            ("root-electr-electromagnet", "electro"),
        ):
            with self.subTest(entry=entry):
                self.assertEqual([part["text"] for part in words[entry]["parts"] if part["focus"]], [expected])
        # 关联链接由 kind 和 text 决定，不能把传记中的 -graphy 链到天气形容词。
        for entry in ("root-graph-biography", "root-bio-biography"):
            self.assertEqual([p["text"] for p in words[entry]["parts"]], ["bio", "graphy"])

    def test_shared_examples_keep_the_same_parts_across_families(self):
        splits = {}
        for word in iter_words([load_morphology_root()]):
            parts = [(part["kind"], part["text"]) for part in word["parts"]]
            self.assertEqual(splits.setdefault(word["en"], parts), parts, word["morph_id"])


class MorphologyPageTests(TestCase):
    """构词数据独立于数据库，访客 GET 不需要场景词导入，也不创建会话；学段标识只读已发布的教材编排。"""

    def test_index_creates_no_session_for_guests(self):
        response = self.client.get("/words/tree/?root=morphology")
        self.assertContains(response, "105 个家族 · 525 条例词")
        self.assertContains(response, 'id="word-morphology-data"', count=1)
        self.assertContains(response, 'aria-current="page"', count=1)
        self.assertNotIn("sessionid", response.cookies)
        self.assertNotContains(response, "去场景页学会它")

    def test_branch_and_entry_deep_links_open_the_right_family(self):
        response = self.client.get("/words/tree/?branch=morph-suffix-ness")
        self.assertTrue(response.context["is_morphology"])
        self.assertFalse(response.context["is_spelling"])
        self.assertEqual(response.context["path_ids"], ["morphology", "morph-suffix", "morph-suffix-ness"])
        for entry, form in (("root-phon-telephone", "phon／phone"), ("root-tele-telephone", "tele-")):
            with self.subTest(entry=entry):
                response = self.client.get("/words/tree/", {"entry": entry})
                self.assertEqual(response.context["selected_word"]["morph_id"], entry)
                self.assertEqual(response.context["selected_word"]["family_form"], form)
                self.assertContains(response, '<p lang="en-GB" class="tree-word-ipa">/ˈtelɪfəʊn/</p>', html=True)
                self.assertContains(response, 'aria-label="构词解析"')
                self.assertContains(response, '?q=telephone')

    def test_word_lookup_and_invalid_links_have_safe_fallbacks(self):
        response = self.client.get("/words/tree/?root=morphology&word=HAPPINESS")
        self.assertEqual(response.context["selected_word"]["morph_id"], "suffix-ness-happiness")
        for query in ("root=morphology&entry=unknown", "root=morphology&branch=unknown",
                      "root=spelling&entry=root-tele-telephone", "branch=spelling-at&entry=root-tele-telephone"):
            with self.subTest(query=query):
                response = self.client.get("/words/tree/?" + query)
                self.assertEqual(response.status_code, 200)
                self.assertFalse(response.context["is_spelling"] and response.context["is_morphology"])

    def test_search_keeps_both_families_of_the_same_spelling(self):
        response = self.client.get('/words/tree/', {'root': 'morphology', 'q': 'telephone'})
        links = [row['url'] for row in response.context['search_results']]
        self.assertEqual(len(links), 2)
        self.assertEqual({self.client.get(link).context['selected_word']['morph_id'] for link in links},
                         {'root-phon-telephone', 'root-tele-telephone'})

    def test_prediction_search_and_scoped_links_focus_on_each_part(self):
        page = self.client.get('/words/tree/', {'root': 'morphology', 'q': 'prediction'})
        self.assertEqual(page.context['match_count'], 3)
        for family, focus in (('prefix-pre', 'pre'), ('root-dict', 'dict'), ('suffix-ion', 'ion')):
            with self.subTest(family=family):
                branch = 'morph-' + family
                scoped = self.client.get('/words/tree/', {'root': 'morphology', 'q': 'prediction', 'within': branch})
                result, = scoped.context['search_results']
                card = self.client.get(result['url'])
                word = card.context['selected_word']
                self.assertEqual(card.context['within'], branch)
                self.assertEqual(word['morph_id'], family + '-prediction')
                self.assertEqual([p['text'] for p in word['parts']], ['pre', 'dict', 'ion'])
                self.assertEqual([p['text'] for p in word['parts'] if p['focus']], [focus])
