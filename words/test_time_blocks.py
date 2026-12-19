import json

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase

from .directory import SCENE_TOPICS
from .time_blocks import SOURCE, attach, load_topics, owned_scenes, resolve, sidebar_blocks, unambiguous, validate

PAIR = {'en': 'in the morning', 'zh': '在早上'}
NEW_WORD = {'en': 'hour', 'ipa': '/ˈaʊə/', 'zh': 'n. 小时', 'emoji': '⏳'}


def sample():
    """一个主题两个分块：第二个分块逐词对应，并关联场景和对应组。"""
    return {'schema_version': 1, 'topics': [{'id': 'time', 'zh': '时间', 'blocks': [
        {'id': 'time-unit', 'zh': '时分秒', 'emoji': '⏰', 'note': '先说几点，再说几分。', 'scenes': ['u-time'],
         'counterparts': ['number-ordinal'],
         'sections': [{'label': '单位', 'words': [NEW_WORD, "o'clock"], 'phrases': [{'en': 'half an hour', 'zh': '半小时'}]}]},
        {'id': 'time-parts', 'zh': '早中晚', 'emoji': '🌅', 'note': 'noon 前用 at。', 'scenes': [], 'counterparts': [],
         'sections': [{'label': '一天的时段', 'pairs': True, 'words': ['morning', 'noon'],
                       'phrases': [PAIR, {'en': 'at noon', 'zh': '在中午'}]}]},
    ]}]}


class TimeBlockValidationTests(SimpleTestCase):
    def test_sample_and_published_source_pass(self):
        validate(sample())
        validate(json.loads(SOURCE.read_text(encoding='utf-8')))

    def test_invalid_data_is_rejected(self):
        def changed(block=0, **fields):
            data = sample()
            data['topics'][0]['blocks'][block].update(fields)
            return data

        def section(block=0, **fields):
            def build():
                data = sample()
                data['topics'][0]['blocks'][block]['sections'][0].update(fields)
                return data
            return build

        def drop_note():
            data = sample()
            del data['topics'][0]['blocks'][0]['note']
            return data

        first = sample()['topics'][0]['blocks'][0]
        cases = [
            ('版本', lambda: {'schema_version': 2, 'topics': sample()['topics']}),
            ('主题的字段', lambda: {**sample(), 'topics': [{'id': 'time', 'zh': '时间'}]}),
            ('主题至少一个分块', lambda: {**sample(), 'topics': [{'id': 'time', 'zh': '时间', 'blocks': []}]}),
            ('分块的字段', drop_note),
            ('分块 ID 无效或重复', lambda: {'schema_version': 1, 'topics': [{'id': 'time', 'zh': '时间', 'blocks': [first, first]}]}),
            ('分块 ID 无效或重复', lambda: changed(id='other-unit')),
            ('分块 time-unit 的 note', lambda: changed(note='')),
            ('分块 time-unit 的 scenes', lambda: changed(scenes=['time'])),
            ('分块 time-unit 的 counterparts', lambda: changed(counterparts=['数字和顺序'])),
            ('分块至少一个小节', lambda: changed(sections=[])),
            ('小节的字段', section(extra='多余的')),
            ('小节名称', section(label='')),
            ('小节至少有词或表达', section(words=[], phrases=[])),
            ('新词的格式', section(words=[{'en': 'hour'}])),
            ('新词的拼写', section(words=[{**NEW_WORD, 'en': 'Hour'}])),
            ('新词的音标', section(words=[{**NEW_WORD, 'ipa': 'aʊə'}])),
            ('新词的释义', section(words=[{**NEW_WORD, 'zh': 'n. hour'}])),
            ('已有词的拼写', section(words=['7 oclock'])),
            ('同一个词在分块里出现多次', section(words=["o'clock", "o'clock"])),
            ('表达的格式', section(phrases=[{'en': 'half an hour'}])),
            ('表达的英文', section(phrases=[{'en': '半小时', 'zh': '半小时'}])),
            ('表达的中文', section(phrases=[{'en': 'half an hour', 'zh': 'half an hour'}])),
            ('表达的标记', section(phrases=[{'en': 'half an hour', 'zh': '半小时', 'form': ''}])),
            ('逐词对应的词和表达数量不同', section(block=1, phrases=[PAIR])),
            ('逐词对应的词和表达数量不同', section(block=1, words=[])),
        ]
        for message, build in cases:
            with self.subTest(message=message, data=build()):
                with self.assertRaisesMessage(ImproperlyConfigured, message):
                    validate(build())

    def test_published_blocks_follow_the_scene_order_and_cover_the_time_scenes(self):
        topics = load_topics()
        topic, = topics
        self.assertEqual((topic['id'], topic['zh']), ('time', '时间'))
        blocks = topic['blocks']
        self.assertEqual([(block['id'], block['zh']) for block in blocks], [
            ('time-year-month-day', '年季月日'), ('time-hour-minute-second', '时分秒'), ('time-week', '星期'),
            ('time-day-parts', '早中晚'), ('time-expressions', '常见表达')])
        # 原来挂在「时间」下的场景都要能从分块页进入，侧栏才不会出现进不去的场景。
        self.assertEqual({f'u-{code}' for code in SCENE_TOPICS['时间']}, owned_scenes())
        self.assertEqual(sidebar_blocks(), {'时间': [
            {'id': 'time-year-month-day', 'zh': '年季月日', 'emoji': '📅'}, {'id': 'time-hour-minute-second', 'zh': '时分秒', 'emoji': '⏰'},
            {'id': 'time-week', 'zh': '星期', 'emoji': '🗓️'}, {'id': 'time-day-parts', 'zh': '早中晚', 'emoji': '🌅'},
            {'id': 'time-expressions', 'zh': '常见表达', 'emoji': '💬'}]})
        months = next(block for block in blocks if block['id'] == 'time-year-month-day')['sections'][2]
        self.assertEqual(months['words'], ['month'] + ['January', 'February', 'March', 'April', 'May', 'June', 'July',
                                                         'August', 'September', 'October', 'November', 'December'])


class TimeBlockStateTests(SimpleTestCase):
    def test_words_resolve_to_scene_cards_then_textbook_cards_and_keep_new_words(self):
        morning = {'id': '1', 'en': 'morning', 'ipa': '/ˈmɔːnɪŋ/', 'zh': 'n. 早晨', 'emoji': '🌅'}
        books = {'year': {'id': 'book-year', 'en': 'year', 'ipa': '/jɪə/', 'zh': 'n. 年', 'emoji': '🗓️'}}
        card = {'en': 'morning', 'ipa': '/ˈmɔːnɪŋ/', 'zh': 'n. 早晨', 'emoji': '🌅', 'card': '1'}
        self.assertEqual(resolve('Morning', {'morning': morning}), card, '大小写不敏感，不带回词位字段')
        self.assertEqual(resolve('year', {'year': books['year']}),
                         {'en': 'year', 'ipa': '/jɪə/', 'zh': 'n. 年', 'emoji': '🗓️', 'card': 'book-year'})
        self.assertEqual(resolve(NEW_WORD, {}), {**NEW_WORD, 'card': None})
        self.assertIsNone(resolve('yesterday', {}), '找不到的已有词留空，不按拼写猜义')

    def test_spellings_with_different_senses_are_not_linked(self):
        may = [{'en': 'May', 'zh': 'n. 五月', 'id': '1'}, {'en': 'May', 'zh': 'n. 五月', 'id': '2'},
               {'en': 'may', 'zh': 'v. 可以', 'id': '3'}]
        self.assertEqual(unambiguous(may[:2])['may']['id'], '1', '同一义项的多个词位回到第一张')
        self.assertEqual(unambiguous(may), {}, '同形不同义时不按拼写选义')

    def test_attach_resolves_cards_links_scenes_and_leaves_the_cache_alone(self):
        books = {'year': {'id': 'book-year', 'en': 'year', 'ipa': '/jɪə/', 'zh': 'n. 年', 'emoji': '🗓️'},
                 'tomorrow': {'id': 'book-tomorrow', 'en': 'tomorrow', 'ipa': '/təˈmɒrəʊ/', 'zh': 'adv. 明天', 'emoji': '🌅'}}
        state = {'scenarios': [{'id': '39', 'code': 'u-months'}, {'id': '15', 'code': 'u-time'}],
                 'words': [{'id': '1', 'en': 'morning', 'ipa': '/ˈmɔːnɪŋ/', 'zh': 'n. 早晨', 'emoji': '🌅', 'scenario': '15'},
                           {'id': '2', 'en': 'May', 'ipa': '/meɪ/', 'zh': 'n. 五月', 'emoji': '🌷', 'scenario': '39'}]}
        attach(state, books)
        self.assertEqual(state['blocks'][0]['zh'], '时间')
        blocks = {block['id']: block for block in state['blocks'][0]['blocks']}
        self.assertEqual(blocks['time-year-month-day']['scenes'], ['39'], '不存在的季节、节日场景不产生空链接')
        self.assertEqual(blocks['time-day-parts']['scenes'], ['15'])
        sections = {section['label']: section for section in blocks['time-year-month-day']['sections']}
        self.assertEqual(sections['年']['words'], [{'en': 'year', 'ipa': '/jɪə/', 'zh': 'n. 年', 'emoji': '🗓️', 'card': 'book-year'}])
        self.assertEqual(sections['月']['words'], [{'en': 'May', 'ipa': '/meɪ/', 'zh': 'n. 五月', 'emoji': '🌷', 'card': '2'}],
                         '库里没有的月份不显示，大小写按拼写匹配')
        # 库里没有的已有词直接留空，新词保留；教材里的 tomorrow 仍能回到教材词卡。
        self.assertEqual([(word['en'], word['card']) for word in sections['日']['words']],
                         [('tomorrow', 'book-tomorrow'), ('yesterday', None), ('date', None)])
        state['blocks'][0]['blocks'][0]['zh'] = '被页面改写'
        again = {'scenarios': [], 'words': []}
        attach(again, {})
        self.assertEqual(again['blocks'][0]['blocks'][0]['zh'], '年季月日')


class TimeBlockPageTests(TestCase):
    def test_sidebar_lists_time_blocks_and_keeps_other_scenes(self):
        response = self.client.get('/words/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-topic="时间"')
        for block in ('time-year-month-day', 'time-hour-minute-second', 'time-week', 'time-day-parts', 'time-expressions'):
            self.assertContains(response, f'data-block="{block}"')
        self.assertNotContains(response, 'data-shortcut=')
        # 空库里没有零散场景，时间场景也不会掉进「其他场景」。
        self.assertNotContains(response, 'data-topic="其他场景"')
        topics = {topic['label']: topic for topic in response.context['topics']}
        self.assertEqual([block['id'] for block in topics['时间']['blocks']], [
            'time-year-month-day', 'time-hour-minute-second', 'time-week', 'time-day-parts', 'time-expressions'])
        self.assertEqual(topics['时间']['scenes'], [])
        self.assertEqual(len(response.context['state']['blocks']), 1)
        self.assertNotIn('blocks', self.client.get('/words/api/state/').json())
