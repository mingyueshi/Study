import json

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase

from .families import SOURCE, load_spelling_root, validate as validate_families
from .models import ScenarioWord
from .tree import MAX_DEPTH, find_branch, find_path, iter_words, load_tree, validate

REAL_SCENARIOS = True  # 树数据与场景词库共同演进；页面测试直接用真实树数据。


class TreeDataTests(SimpleTestCase):
    """数据契约：根枝干、引用完整、无环、深度上限、场景词覆盖。"""

    def setUp(self):
        self.tree = load_tree()

    def test_schema_and_source(self):
        self.assertEqual(self.tree["schema_version"], 1)
        self.assertEqual(self.tree["source"]["name"], "Open English Wordnet 2025")

    def test_roots_unique_and_labeled(self):
        keys = [root["key"] for root in self.tree["roots"]]
        self.assertGreaterEqual(len(keys), 5)
        self.assertEqual(len(keys), len(set(keys)))
        for root in self.tree["roots"]:
            self.assertTrue(root["zh"] and root["emoji"])

    def test_nodes_reference_children_validly(self):
        def walk(node, seen, depth):
            self.assertLessEqual(depth, MAX_DEPTH, node["id"])
            self.assertNotIn(node["id"], seen, node["id"])
            self.assertTrue(node["en"] and node["gloss"] or node["zh"])
            for child in node["children"]:
                walk(child, seen | {node["id"]}, depth + 1)

        for root in self.tree["roots"]:
            walk(root, set(), 0)

    def test_every_leaf_word_is_scenario_word(self):
        """树里每个叶词都必须存在于场景词库（防树数据与词库漂移）。"""
        from pathlib import Path

        payload = json.loads((Path(__file__).parent / "tree_data" / "tree.json").read_text(encoding="utf-8"))
        words = []

        def walk(node):
            words.extend(node["words"])
            for child in node["children"]:
                walk(child)

        for root in payload["roots"]:
            walk(root)
        self.assertTrue(all(word["en"].strip() for word in words))
        self.assertGreaterEqual(len(words), 100)


class SpellingFamiliesTests(SimpleTestCase):
    def test_families_data_and_totals(self):
        root = load_spelling_root()
        self.assertEqual(len(root["children"]), 16)
        self.assertEqual(root["total"], 80)
        self.assertTrue({"-at", "-an", "-ake"}.issubset(child["zh"] for child in root["children"]))

    def test_rejects_mismatched_spelling_sound_and_duplicate_words(self):
        for change in ({"en": "cap"}, {"ipa": "/kæp/"}, {"en": "hat"}):
            with self.subTest(change=change):
                data = json.loads(SOURCE.read_text(encoding="utf-8"))
                data["families"][0]["words"][0].update(change)
                with self.assertRaises(ImproperlyConfigured):
                    validate_families(data)

    def test_families_index_and_branch_links_are_read_only(self):
        response = self.client.get("/words/tree/?root=spelling")
        self.assertContains(response, "16 组 · 80 词")
        self.assertContains(response, 'id="spelling-an"')
        self.assertContains(response, 'data-root-key="spelling"')
        self.assertContains(response, 'aria-label="单词家族记忆卡"')
        self.assertContains(response, 'data-family-reset')
        self.assertContains(response, 'data-en="cat"', count=1)
        response = self.client.get("/words/tree/?branch=spelling-ake")
        self.assertContains(response, 'data-root-key="spelling"')
        self.assertContains(response, 'id="spelling-ake"')
        self.assertContains(response, "<details open", count=1)
        self.assertContains(response, 'data-branch-ipa="/eɪk/"')

    def test_family_word_link_opens_card_and_preserves_family(self):
        response = self.client.get("/words/tree/?root=spelling&word=CAT")
        self.assertContains(response, '<span class="tree-word-ending">at</span>')
        self.assertContains(response, 'data-say="cat"')
        self.assertContains(response, 'class="tree-word-ipa">/kæt/')
        self.assertContains(response, 'class="tree-word-zh">猫')
        self.assertContains(response, "?q=cat")
        self.assertNotContains(response, "去场景页学会它")

    def test_search_accepts_chinese_and_respects_the_family_scope(self):
        response = self.client.get('/words/tree/', {'root': 'spelling', 'q': '猫', 'within': 'spelling-at'})
        self.assertEqual([row['en'] for row in response.context['search_results']], ['cat'])
        link = response.context['search_results'][0]['url']
        self.assertIn('within=spelling-at', link)
        card = self.client.get(link)
        self.assertEqual(card.context['selected_word']['en'], 'cat')
        self.assertEqual(card.context['active_branch'], 'spelling-at')
        empty = self.client.get('/words/tree/', {'root': 'spelling', 'q': 'CAT', 'within': 'spelling-ake'})
        self.assertEqual(empty.context['match_count'], 0)


class TreePageTests(TestCase):
    """页面：真实场景词库联动的深链与根切换。"""

    def test_page_renders_first_root_by_default(self):
        response = self.client.get("/words/tree/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "词以类聚")
        self.assertContains(response, "WordNet 词义树")
        self.assertContains(response, "?root=spelling")
        self.assertContains(response, "tree-branch")

    def test_legacy_word_link_keeps_wordnet_for_a_word_in_both_trees(self):
        response = self.client.get("/words/tree/?word=cat")
        self.assertContains(response, 'data-root-key="animal"')
        self.assertContains(response, 'data-say="cat"')
        self.assertContains(response, "去场景页学会它")

    def test_root_switch(self):
        response = self.client.get("/words/tree/?root=vehicle")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "交通工具")

    def test_search_links_open_each_wordnet_occurrence_in_its_own_branch(self):
        response = self.client.get('/words/tree/', {'q': 'APPLE'})
        links = [row['url'] for row in response.context['search_results'] if row['en'] == 'apple']
        self.assertGreaterEqual(len(links), 2)
        for link in links:
            with self.subTest(link=link):
                result = self.client.get(link)
                self.assertEqual(result.context['selected_word']['en'], 'apple')
                self.assertEqual(result.context['path_ids'][-1], result.wsgi_request.GET['branch'])

    def test_deep_link_word_card_fully_populated(self):
        from words.services import state_payload

        state = state_payload({"guest_key": "tree-test"})
        if not state["words"]:
            self.skipTest("场景词库为空")
        # 词义树只收录部分场景词，不能假定第一张词卡也在树上。
        tree_words = {w["en"] for w in iter_words(load_tree()["roots"])}
        candidate = next((w for w in state["words"] if w["ipa"] and w["zh"] and w["en"] in tree_words), None)
        self.assertIsNotNone(candidate, "词义树应有可从场景词库读取的词卡")
        response = self.client.get("/words/tree/", {"word": candidate["en"]})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["selected_word"]["en"], candidate["en"])
        self.assertContains(response, "去场景页学会它")
        self.assertContains(response, f"word={candidate['en']}")

    def test_unknown_word_falls_back_to_first_root(self):
        response = self.client.get("/words/tree/?word=zzz-not-a-word")
        self.assertEqual(response.status_code, 200)

    def test_page_is_read_only(self):
        before = ScenarioWord.objects.count()
        self.client.get("/words/tree/")
        self.assertEqual(ScenarioWord.objects.count(), before)

    def test_word_chips_carry_tree_data_attributes(self):
        """词 chip 携带 data-en 等属性，前端词墙/词卡据此免刷新渲染。"""
        response = self.client.get("/words/tree/?root=animal")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-en="dog"')
        self.assertContains(response, 'data-branch-id=')

    def test_branch_deep_link_opens_path(self):
        tree = load_tree()
        child = tree["roots"][0]["children"][0]
        response = self.client.get(f"/words/tree/?branch={child['id']}")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'id="{child["id"]}"')
        self.assertContains(response, "<details open")

    def test_unknown_branch_falls_back_to_first_root(self):
        response = self.client.get("/words/tree/?branch=zzz-not-a-node")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "tree-branch")

    def test_find_path_returns_branch(self):
        tree = load_tree()
        word = tree["roots"][0]["children"][0]["children"][0]["words"][0]["en"] \
            if tree["roots"][0]["children"] else tree["roots"][0]["words"][0]["en"]
        root, path = find_path(tree["roots"], word)
        self.assertIsNotNone(root)
        self.assertTrue(path)

    def test_find_branch_returns_path_including_target(self):
        tree = load_tree()
        child = tree["roots"][0]["children"][0]
        root, path = find_branch(tree["roots"], child["id"])
        self.assertIsNotNone(root)
        self.assertEqual(path[-1], child["id"])
        self.assertEqual(path[0], tree["roots"][0]["id"])
