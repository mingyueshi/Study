import json

from django.contrib.auth import get_user_model
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from config.test_helpers import home_pages

from .families import SOURCE, load_spelling_root, validate as validate_families


class SpellingFamiliesTests(SimpleTestCase):
    def test_families_data_and_totals(self):
        root = load_spelling_root()
        families = {child["zh"]: child for child in root["children"]}
        self.assertEqual(len(families), 80)
        self.assertEqual(root["total"], 400)
        self.assertTrue({"-at", "-an", "-ake", "-air", "-ook", "-ite",
                         "-ail", "-oon", "-ear", "-own", "-are"}.issubset(families))
        for family in families.values():
            with self.subTest(ending=family["zh"]):
                # 听音拼词的每轮有五个不同的词头，听音或看提示均可独立作答。
                for field in ("stem", "ipa", "zh"):
                    self.assertEqual(len({word[field] for word in family["words"]}), 5)
        self.assertEqual(families["-ow"]["ipa"], "/əʊ/")
        self.assertEqual({word["en"] for word in families["-ow"]["words"]},
                         {"snow", "grow", "show", "blow", "slow"})

    def test_rejects_mismatched_spelling_sound_and_duplicate_words(self):
        for change in ({"en": "cap"}, {"ipa": "/kæp/"}, {"en": "hat"}):
            with self.subTest(change=change):
                data = json.loads(SOURCE.read_text(encoding="utf-8"))
                data["families"][0]["words"][0].update(change)
                with self.assertRaises(ImproperlyConfigured):
                    validate_families(data)

    def test_families_index_and_branch_links_are_read_only(self):
        response = self.client.get("/words/tree/?root=spelling")
        self.assertContains(response, "80 组 · 400 词")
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

    def test_new_family_keeps_spelling_and_sound_together(self):
        page = self.client.get('/words/tree/?branch=spelling-ite&word=write')
        self.assertContains(page, 'data-branch-ipa="/aɪt/"')
        self.assertEqual(page.context['active_branch'], 'spelling-ite')
        self.assertEqual(page.context['selected_word']['stem'], 'wr')
        self.assertContains(page, 'class="tree-word-ipa">/raɪt/')
        scoped = self.client.get('/words/tree/?q=睡觉&within=spelling-eep')
        self.assertEqual([row['en'] for row in scoped.context['search_results']], ['sleep'])


class TreePageTests(SimpleTestCase):
    """两种词族不需要访问场景词库，旧词义链接仍有去处。"""

    def test_default_page_starts_with_spelling_without_a_session(self):
        response = self.client.get('/words/tree/')
        self.assertContains(response, '词以类聚')
        self.assertContains(response, 'data-root-key="spelling"')
        self.assertContains(response, '80 组 · 400 词')
        self.assertContains(response, 'data-family-memory')
        self.assertNotIn('sessionid', response.cookies)
        self.assertEqual(self.client.post('/words/tree/').status_code, 405)

    def test_all_views_offer_seven_modes_without_retired_categories(self):
        modes = ('spelling', 'morphology', 'family', 'contrast', 'lab', 'compound', 'practice')
        for root in modes:
            with self.subTest(root=root):
                page = self.client.get('/words/tree/', {'root': root})
                self.assertEqual(page.context['selected_root']['key'], root)
                if root not in ('lab', 'practice'):
                    self.assertContains(page, f'data-root-key="{root}"')
                for mode in modes:
                    self.assertContains(page, f'href="/words/tree/?root={mode}"')
                self.assertContains(page, 'aria-current="page"', count=1)
                self.assertContains(page, 'href="/words/"')
                self.assertNotIn('sessionid', page.cookies)
                if root != 'practice':
                    self.assertNotContains(page, 'data-bank-url')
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


class TreeActivitiesTests(SimpleTestCase):
    def test_plain_reading_article_and_question_deep_links(self):
        url = '/words/tree/?root=practice&kind=reading'
        for query, base, first in [('', 'strong', 'reading-stronger'),
                                   ('&passage=bogus', 'strong', 'reading-stronger'),
                                   ('&passage=write', 'write', 'reading-writer'),
                                   ('&passage=write&question=reading-strength', 'strong', 'reading-strength')]:
            with self.subTest(query=query):
                detail = self.client.get(url + query)
                self.assertEqual(detail.context['sample_question']['id'], first)
                self.assertEqual(detail.context['sample_passage']['title'], detail.context['passages'][base]['title'])
                lines = detail.context['sample_passage']['lines']
                self.assertEqual(sum('___' in line['masked'] for line in lines), 3)
                self.assertContains(detail, '选短文')

    def test_practice_filters_and_plain_page(self):
        for kind in ('odd', 'listen', 'build', 'meaning', 'spell', 'form', 'homophone', 'apply',
                     'picture', 'split', 'context', 'transfer', 'fill', 'correct', 'reading', 'recall', 'usage'):
            with self.subTest(kind=kind):
                page = self.client.get('/words/tree/', {'root': 'practice', 'kind': kind, 'size': '5'})
                self.assertEqual(len(page.context['questions']), 1965)
                self.assertEqual(page.context['practice_size'], '5')
                self.assertContains(page, 'data-owner="guest"')
                self.assertContains(page, 'data-practice-static')
                first, second = page.context['sample_question'], page.context['next_question']
                self.assertEqual((first['kind'], second['kind']), (kind, kind))
                self.assertNotEqual(first['id'], second['id'])
                detail = self.client.get('/words/tree/', {'root': 'practice', 'kind': kind, 'question': second['id']})
                self.assertEqual(detail.context['sample_question'], second)
                self.assertContains(detail, '看答案和解析')
                self.assertNotContains(detail, 'data-tree-clear-search')

    def test_practice_invalid_links_and_unrelated_word_params(self):
        page = self.client.get('/words/tree/?root=practice&kind=no&size=-5&question=bad&word=bad&q=invalid')
        self.assertEqual((page.context['practice_kind'], page.context['practice_size']), ('all', '10'))
        self.assertNotContains(page, 'tree-search-results')
        for root in ('lab', 'compound', 'practice'):
            self.assertEqual(self.client.post('/words/tree/?root=' + root).status_code, 405)


class TreeEntryTests(TestCase):
    def test_practice_storage_is_scoped_per_account(self):
        for name in ('study_first', 'study_second'):
            user = get_user_model().objects.create_user(name)
            self.client.force_login(user)
            page = self.client.get('/words/tree/?root=practice')
            self.assertContains(page, f'data-owner="user-{user.pk}"')
            self.assertNotContains(page, 'data-owner="guest"')
            self.client.logout()

    def test_english_home_links_to_word_tree(self):
        pages = list(home_pages(self, area='english'))
        matches = [page for page in pages if b'href="/words/tree/"' in page.content]
        self.assertEqual(len(matches), 1)
        page = matches[0]
        self.assertContains(page, '拼写家族')
        self.assertContains(page, '词根词缀')
        self.assertContains(page, '构词实验室')
        self.assertContains(page, '专项练习')
        self.assertContains(page, '复合词工坊')
        self.assertNotContains(page, 'WordNet 词义树')

    def test_topic_pages_read_aloud_in_british_english(self):
        for root in ('spelling', 'morphology', 'family', 'contrast', 'lab', 'compound', 'practice', 'explore'):
            with self.subTest(root=root):
                page = self.client.get('/words/tree/', {'root': root})
                # 课程音标是英式，页面声明口音后朗读优先英式发音人。
                self.assertContains(page, 'data-speech-lang="en-GB"', count=1)
                # 设置组默认隐藏，脚本可用后才显示，禁用脚本时不留失效控件。
                self.assertContains(page, 'data-tts-settings hidden')
                self.assertContains(page, 'id="tts-voice"', count=1)
                self.assertContains(page, 'href="/words/maps/"')

    def test_only_the_practice_page_compacts_the_title_card(self):
        # 练习页把标题卡压成一行，让第一道题的选项进入首屏；其他模式沿用专题页的标题卡。
        self.assertContains(self.client.get('/words/tree/?root=practice'),
                            'study-reading-hero tree-hero-compact', count=1)
        for root in ('spelling', 'morphology', 'family', 'contrast', 'lab', 'compound', 'explore'):
            with self.subTest(root=root):
                self.assertNotContains(self.client.get('/words/tree/', {'root': root}), 'tree-hero-compact')
