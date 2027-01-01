"""词以类聚与其他入口的双向链接：只按整词匹配课程索引，不合并词表。"""
from django.test import SimpleTestCase, TestCase
from lexicon.models import LexicalEntry

from .crosslinks import course_word, outside_links, tree_link
from .directory import add_topic_links
from .tests import word_row


class CourseWordTests(SimpleTestCase):
    def test_only_whole_english_heads_in_the_course_index_match(self):
        self.assertEqual(course_word(' Snow '), 'snow')
        self.assertEqual(course_word('TRAIN'), 'train')
        for text in ('', None, 'snow ball', 'sno', '阳光', 'phew', 'go to school', 'snow\nball'):
            with self.subTest(text=text):
                self.assertEqual(course_word(text), '')

    def test_tree_link_points_at_the_explore_page_of_the_matched_head(self):
        self.assertEqual(tree_link('Snow'), {'label': '词以类聚', 'word': 'snow',
                                             'url': '/words/tree/?root=explore&q=snow#tree-results'})
        self.assertIsNone(tree_link('phew'))
        self.assertIsNone(tree_link(''))

    def test_scene_cards_link_to_the_tree_only_when_the_head_is_indexed(self):
        state = {'words': [{'en': 'go to school'}, {'en': 'Dance'}, {'en': 'skip'}],
                 'extensions': [{'en': 'Shelf', 'stage': 'junior'}, {'en': 'stroll', 'stage': 'junior'}]}
        add_topic_links(state)
        self.assertEqual([word.get('topic', {}).get('label') for word in state['words']],
                         ['go 出门指南', '词以类聚', None])
        self.assertEqual(state['words'][1]['topic']['url'], '/words/tree/?root=explore&q=dance#tree-results')
        self.assertEqual([word.get('topic', {}).get('label') for word in state['extensions']], ['词以类聚', None])


class CrossPageLinkTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        import io

        from django.core.management import call_command

        from catalog.importing import import_snapshot
        from catalog.models import ContentItem
        from catalog.tests import english_snapshot

        from .models import LearningTarget, Scenario, ScenarioWord
        from .test_targets import release

        call_command('seed_platform', stdout=io.StringIO())
        snapshot = english_snapshot()
        snapshot['modules'][0]['data']['ENGLISH_UNITS'][0]['words'][0].update(key='4a-u1:sport')
        snapshot['modules'][0]['data']['ENGLISH_UNITS'].append({
            'id': '4a-u6', 'book': '四年级上册', 'name': 'Unit 6  Find your way',
            'words': [{'key': '4a-u6:right', 'unitId': '4a-u6', 'en': 'right', 'ipa': '/raɪt/', 'zh': 'adv. 向右', 'emoji': '➡️'}],
        })
        import_snapshot(snapshot, publish=True)
        cls.right = ContentItem.objects.get(source_key='primary:english:4a-u6:4a-u6:right')
        cls.sport = ContentItem.objects.get(source_key='primary:english:4a-u1:4a-u1:sport')
        targets = release('tree-links', [word_row('dance', '/dɑːns/', 'v. 跳舞'), word_row('sing', '/sɪŋ/', 'v. 唱歌')])
        scenario = Scenario.objects.create(code='u-actions', name='Action Words', zh='动作', emoji='🏃', color='#f15bb5', order=0)
        for record in targets.records.select_related('binding__sense'):
            goal = LearningTarget.objects.create(label=record.headword, sense=record.binding.sense,
                                                 pronunciation=record.binding.pronunciation, evidence=record)
            ScenarioWord.objects.create(en=record.headword, target=goal, entry_id=record.binding.sense.entry_id,
                                        scenario=scenario, emoji='💃')

    def test_explore_lists_scene_textbook_and_dictionary_entries_for_an_indexed_head(self):
        self.assertEqual(outside_links('dance'), [
            {'label': '场景单词 · 动作', 'url': '/words/?word=dance'},
            {'label': '查词典', 'url': '/dictionary/?q=dance&scope=english'},
        ])
        self.assertEqual(outside_links('right'), [
            {'label': '教材词卡 · Unit 6 Find your way', 'url': f'/items/{self.right.pk}/'},
            {'label': '查词典', 'url': '/dictionary/?q=right&scope=english'},
        ])
        page = self.client.get('/words/tree/?root=explore&q=Dance')
        self.assertContains(page, 'aria-label="这个词在其他页面的入口"')
        self.assertContains(page, 'href="/words/?word=dance"')
        self.assertContains(page, 'href="/dictionary/?q=dance&amp;scope=english"')
        # 学段说明里会出现「教材词卡」四个字，这里只排除链接。
        self.assertNotContains(page, '教材词卡 · ')
        page = self.client.get('/words/tree/?root=explore&q=right')
        self.assertContains(page, f'href="/items/{self.right.pk}/"')

    def test_explore_gives_no_outside_entries_for_partial_chinese_or_unindexed_queries(self):
        for query in ('阳光', 'sno', 'phew', 'snow ball'):
            with self.subTest(query=query):
                self.assertEqual(course_word(query), '')
                page = self.client.get('/words/tree/?root=explore', {'q': query})
                self.assertNotContains(page, 'tree-outside')
        page = self.client.get('/words/tree/?root=explore&q=zzz')
        self.assertNotContains(page, 'tree-outside')
        self.assertContains(page, '还没找到')

    def test_textbook_cards_link_back_to_the_explore_page(self):
        page = self.client.get('/books/primary-english-first/?unit=4a-u6&tab=words')
        self.assertContains(page, 'href="/words/tree/?root=explore&amp;q=right#tree-results">词以类聚 ↗</a>', count=1)
        page = self.client.get(f'/items/{self.right.pk}/')
        self.assertContains(page, 'href="/words/tree/?root=explore&amp;q=right#tree-results">词以类聚 · 一词多学 →</a>', count=1)
        for url in ('/books/primary-english-first/?unit=4a-u1&tab=words', f'/items/{self.sport.pk}/'):
            with self.subTest(url=url):
                self.assertNotContains(self.client.get(url), '/words/tree/?root=explore')


class DictionaryLinkTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        from lexicon.importing import stage_manifest
        from lexicon.models import LexicalEntry, Pronunciation, Sense
        from lexicon.services import activate_release, review_objects

        from lexicon.tests.helpers import allow_public, manifest, row

        cls.release, _ = stage_manifest(manifest([row('right', word='right', meaning='正式释义'), row('phew', word='phew', meaning='测试用')]))
        allow_public(cls.release.source)
        activate_release(cls.release.pk, expected_current='', reason='测试启用')
        for model in [LexicalEntry, Sense, Pronunciation]:
            review_objects(model.objects.all(), publish=True)

    def test_lookup_and_detail_offer_the_tree_for_an_indexed_english_head(self):
        for query in ({'q': 'right', 'scope': 'english'}, {'q': 'RIGHT'}):
            with self.subTest(query=query):
                page = self.client.get('/dictionary/', query)
                self.assertContains(page, 'id="tree-teaching-title"')
                self.assertContains(page, 'href="/words/tree/?root=explore&amp;q=right#tree-results"', count=1)
        for query in ({'q': 'phew', 'scope': 'english'}, {'q': '学', 'scope': 'character'}, {'q': 'right hand', 'scope': 'english'}):
            with self.subTest(query=query):
                self.assertNotContains(self.client.get('/dictionary/', query), 'tree-teaching-title')
        right = LexicalEntry.objects.get(headword='right')
        page = self.client.get(f'/dictionary/{right.pk}/')
        self.assertContains(page, 'href="/words/tree/?root=explore&amp;q=right#tree-results"', count=1)
        phew = LexicalEntry.objects.get(headword='phew')
        self.assertNotContains(self.client.get(f'/dictionary/{phew.pk}/'), 'tree-teaching-title')
