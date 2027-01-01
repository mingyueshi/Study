"""课内词的学段标识、一词多学的学段筛选和未收录课内词的兜底。"""
import io
import json
from urllib.parse import parse_qs, urlsplit

from django.test import SimpleTestCase, TestCase

from .crosslinks import mind_map_links, nearby_heads, outside_word
from .stages import CODES, ORDER, Stages, plain_head, tier_index
from .tree_connections import course_index, explore_context

BOOK = {'book': '四年级上册', 'units': ['Unit 6 Find your way'], 'stage': 'primary'}


class StageRuleTests(SimpleTestCase):
    def test_single_english_heads_are_matched_case_insensitively(self):
        self.assertEqual((plain_head(' Big '), plain_head('T-shirt'), plain_head('Mr'), plain_head('ice cream'),
                          plain_head("don't"), plain_head(''), plain_head(None), plain_head('阳光')),
                         ('big', '', 'mr', '', '', '', '', ''))

    def test_tiers_come_from_the_scene_vocabulary_only(self):
        tiers = tier_index()
        stages = Stages()
        self.assertEqual((stages.of('big')['code'], stages.of('big')['label']), ('primary', '小学'))
        self.assertEqual((stages.of('beach')['code'], stages.of('BEACH')['stage']), ('junior', 'junior'))
        self.assertEqual(stages.of('bilingual'), {'code': 'other', 'label': '拓展', 'note': '不在分级词表和已发布教材里',
                                                  'stage': 'other', 'textbook': False})
        self.assertIsNone(stages.of('ice cream'))
        self.assertTrue(all(CODES[code] for code in ORDER))

    def test_textbook_wins_when_equally_low_and_notes_a_higher_tier(self):
        stages = Stages({'right': BOOK, 'beach': BOOK, 'carefully': BOOK, 'big': {**BOOK, 'stage': 'junior'}})
        right = stages.of('right')
        self.assertEqual((right['code'], right['label'], right['note'], right['stage']), (
            'textbook', '教材 · 四年级上册', 'Unit 6 Find your way', 'primary'))
        # 分级是初中、教材在四年级：按教材算小学，并注明分级。
        self.assertEqual((stages.of('beach')['stage'], stages.of('beach')['note']), ('primary', 'Unit 6 Find your way（分级：初中）'))
        self.assertEqual(stages.of('carefully')['code'], 'textbook')
        # 分级是小学、教材在初中：取较低的小学。
        self.assertEqual((stages.of('big')['code'], stages.of('big')['stage'], stages.of('big')['note']), (
            'primary', 'primary', '教材 四年级上册 Unit 6 Find your way'))
        # 教材的学段名称对不上分级时仍算课内词。
        self.assertEqual(Stages({'bilingual': {**BOOK, 'stage': ''}}).of('bilingual')['code'], 'textbook')
        self.assertEqual(Stages({}).of('right')['textbook'], False)

    def test_mind_map_and_nearby_heads(self):
        self.assertEqual(mind_map_links('Teacher'), [{'label': '思维导图 · 学校', 'url': '/words/maps/?map=school&node=teacher'}])
        self.assertEqual(mind_map_links('zzz'), [])
        self.assertEqual(nearby_heads('feeling'), ['feel'])
        self.assertTrue({'late'} <= set(nearby_heads('later')))
        self.assertEqual((nearby_heads('ab'), nearby_heads('zzz'), nearby_heads('冰')), ([], [], []))


class StagePageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command

        from catalog.importing import import_snapshot
        from catalog.tests import english_snapshot

        call_command('seed_platform', stdout=io.StringIO())
        snapshot = english_snapshot()
        snapshot['modules'][0]['data']['ENGLISH_UNITS'][0]['words'][0].update(key='4a-u1:sport')
        snapshot['modules'][0]['data']['ENGLISH_UNITS'].append({
            'id': '4a-u6', 'book': '四年级上册', 'name': 'Unit 6  Find your way',
            'words': [{'key': f'4a-u6:{word}', 'unitId': '4a-u6', 'en': word, 'ipa': '/x/', 'zh': '测试', 'emoji': '➡️'}
                      for word in ('right', 'feeling')],
        })
        import_snapshot(snapshot, publish=True)

    def badge(self, page, word):
        self.assertContains(page, f'data-explore-word="{word}"')
        return page.content.decode().split(f'data-explore-word="{word}"')[1].split('</h3>')[0]

    def test_cards_show_the_stage_from_tiers_or_textbook(self):
        page = self.client.get('/words/tree/', {'root': 'spelling', 'word': 'big'})
        self.assertContains(page, '<span class="tree-stage" data-stage="primary">小学</span>', html=True)
        stages = json.loads(page.content.decode().split('id="tree-stages-data"')[1].split('</script>')[0].split('>', 1)[1])
        self.assertEqual(stages['big']['label'], '小学')
        self.assertNotIn('bilingual', stages)
        for params, word, code in [({'entry': 'prefix-re-rewrite'}, 'rewrite', None), ({'root': 'family', 'branch': 'family-care', 'word': 'carefully'}, 'carefully', 'other'),
                                   ({'root': 'contrast', 'branch': 'contrast-right-write', 'word': 'right'}, 'right', 'textbook'),
                                   ({'root': 'compound', 'word': 'sunflower'}, 'sunflower', 'primary'),
                                   ({'root': 'lab', 'base': 'write', 'prefix': 're'}, 'rewrite', None)]:
            with self.subTest(params=params):
                content = self.client.get('/words/tree/', params).content.decode()
                self.assertIn('class="tree-stage"', content)
                if code:
                    self.assertIn(f'<span class="tree-stage" data-stage="{code}"', content)
        # 搜索结果里也带学段。
        self.assertIn('class="tree-stage" data-stage="primary">小学</span>', self.client.get(
            '/words/tree/', {'root': 'spelling', 'q': 'big'}).content.decode())

    def test_explore_filters_by_stage_and_keeps_it_when_paging(self):
        page = self.client.get('/words/tree/?root=explore&q=right')
        self.assertIn('<span class="tree-stage" data-stage="textbook" title="Unit 6 Find your way">教材 · 四年级上册</span>',
                      self.badge(page, 'right'))
        filters = page.context['stage_filters']
        self.assertEqual([(f['code'], f['label']) for f in filters], [('', '全部'), *[(code, CODES[code]) for code in ORDER]])
        self.assertContains(page, 'aria-label="按学段筛选"')
        self.assertContains(page, '<option value="textbook"', html=True)
        self.assertGreaterEqual(next(f for f in filters if f['code'] == 'textbook')['count'], 1)
        for code, word, missing in [('textbook', 'right', 'big'), ('primary', 'right', 'bilingual'), ('other', 'bilingual', 'big')]:
            with self.subTest(stage=code):
                page = self.client.get('/words/tree/', {'root': 'explore', 'stage': code})
                self.assertEqual(page.context['stage'], code)
                words = {row['en'] for row in page.context['matches'].paginator.object_list}
                self.assertIn(word, words)
                self.assertNotIn(missing, words)
                self.assertIn(f'<option value="{code}" selected', page.content.decode())
        page = self.client.get('/words/tree/', {'root': 'explore', 'q': 'a', 'stage': 'primary', 'page': 2})
        self.assertEqual(page.context['matches'].number, 2)
        self.assertContains(page, 'stage=primary&amp;page=3#tree-results">下一页')
        self.assertEqual(self.client.get('/words/tree/', {'root': 'explore', 'stage': 'nonsense'}).context['stage'], '')
        page = self.client.get('/words/tree/', {'root': 'explore', 'q': 'big', 'stage': 'textbook'})
        self.assertContains(page, '「big」的相关词里没有这个学段的词')

    def test_mind_maps_link_from_the_explore_page(self):
        page = self.client.get('/words/tree/?root=explore&q=teacher')
        self.assertContains(page, 'href="/words/maps/?map=school&amp;node=teacher">思维导图 · 学校')

    def test_unindexed_textbook_words_keep_their_entries_and_nearby_course_words(self):
        self.assertEqual(outside_word('Feeling'), 'feeling')
        self.assertEqual((outside_word('zzz'), outside_word('ice cream'), outside_word('阳光')), ('', '', ''))
        page = self.client.get('/words/tree/', {'root': 'explore', 'q': 'feeling'})
        self.assertContains(page, 'aria-label="这个词在其他页面的入口"')
        self.assertContains(page, '教材词卡 · Unit 6 Find your way')
        self.assertContains(page, '课程里还没有「feeling」')
        self.assertEqual([(row['en'], row['stage']['code']) for row in page.context['nearby']], [('feel', Stages().of('feel')['code'])])
        page = self.client.get('/words/tree/?root=explore&q=zzz')
        self.assertNotContains(page, 'tree-outside')
        self.assertContains(page, '还没找到「zzz」')
        self.assertEqual(explore_context('TRAIN', 1)['matches'][0]['en'], 'train')
