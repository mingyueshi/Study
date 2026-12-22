import json

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase

from .families import SOURCE, load_spelling_root, validate as validate_families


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


class TreePageTests(SimpleTestCase):
    """两种词族不需要访问场景词库，旧词义链接仍有去处。"""

    def test_default_page_starts_with_spelling_without_a_session(self):
        response = self.client.get('/words/tree/')
        self.assertContains(response, '词以类聚')
        self.assertContains(response, 'data-root-key="spelling"')
        self.assertContains(response, '16 组 · 80 词')
        self.assertContains(response, 'data-family-memory')
        self.assertNotIn('sessionid', response.cookies)
        self.assertEqual(self.client.post('/words/tree/').status_code, 405)

    def test_both_views_offer_only_spelling_and_morphology(self):
        for root in ('spelling', 'morphology'):
            with self.subTest(root=root):
                page = self.client.get('/words/tree/', {'root': root})
                self.assertContains(page, f'data-root-key="{root}"')
                self.assertContains(page, '?root=spelling')
                self.assertContains(page, '?root=morphology')
                self.assertContains(page, 'aria-current="page"', count=1)
                self.assertContains(page, 'href="/words/"')
                for text in ('WordNet', '词义树', 'data-scene-url', 'data-scene=', '去场景页学会它'):
                    self.assertNotContains(page, text)

    def test_retired_categories_and_unknown_branches_open_spelling(self):
        for query in ('root=animal', 'root=vehicle', 'branch=oewn-01505702-n', 'branch=unknown'):
            with self.subTest(query=query):
                page = self.client.get('/words/tree/?' + query)
                self.assertContains(page, 'data-root-key="spelling"')
                self.assertNotContains(page, 'oewn-')
                self.assertEqual(page.context['active_branch'], '')

    def test_old_word_links_lead_to_the_scene_card(self):
        for params, target in [
            ({'word': 'cat'}, '/words/?word=cat'),
            ({'root': 'vehicle', 'word': 'plane', 'branch': 'oewn-03515727-n'}, '/words/?word=plane'),
            ({'branch': 'oewn-01505702-n', 'word': 'kite'}, '/words/?word=kite'),
        ]:
            with self.subTest(params=params):
                response = self.client.get('/words/tree/', params)
                self.assertRedirects(response, target, fetch_redirect_response=False)

    def test_spelling_branch_without_root_still_opens_its_own_card(self):
        response = self.client.get('/words/tree/?branch=spelling-at&word=cat')
        self.assertEqual(response.context['active_branch'], 'spelling-at')
        self.assertEqual(response.context['selected_word']['en'], 'cat')
        self.assertContains(response, 'data-say="cat"')

    def test_morphology_prefers_entry_then_family_then_course_order(self):
        for params, family in [
            ({'branch': 'morph-root'}, 'phon'),
            ({'branch': 'morph-root-tele'}, 'tele'),
            ({'branch': 'morph-root-tele', 'entry': 'root-phon-telephone'}, 'phon'),
        ]:
            with self.subTest(params=params):
                page = self.client.get('/words/tree/', {'word': 'telephone', **params})
                self.assertEqual(page.context['active_branch'], f'morph-root-{family}')
                self.assertEqual(page.context['selected_word']['morph_id'], f'root-{family}-telephone')

    def test_default_search_uses_spelling_and_ignores_retired_scope(self):
        page = self.client.get('/words/tree/?q=cat&within=oewn-01505702-n')
        self.assertEqual(page.context['within'], '')
        link = page.context['search_results'][0]['url']
        self.assertIn('root=spelling', link)
        self.assertEqual(self.client.get(link).context['selected_word']['en'], 'cat')


class TreeEntryTests(TestCase):
    def test_english_home_links_to_both_word_families(self):
        page = self.client.get('/', {'area': 'english'})
        self.assertContains(page, 'href="/words/tree/"')
        self.assertContains(page, '拼写家族')
        self.assertContains(page, '词根词缀')
        self.assertNotContains(page, 'WordNet 词义树')
