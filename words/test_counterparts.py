import json

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase

from .counterparts import SOURCE, add_counterparts, build_rows, load_groups, validate


def sample():
    """两组合法数据：pig 同时出现在两组，用来核对多组顺序。"""
    return {'schema_version': 1, 'groups': [
        {'id': 'animal-meat', 'zh': '动物和肉', 'emoji': '🥩', 'note': '猪、牛、羊的肉换一个词。', 'from': '动物', 'to': '肉',
         'pairs': [{'from': {'en': 'pig', 'ipa': '/pɪɡ/', 'zh': 'n. 猪', 'emoji': '🐷'},
                    'to': {'en': 'pork', 'ipa': '/pɔːk/', 'zh': 'n. 猪肉'}},
                   {'from': {'en': 'cow', 'ipa': '/kaʊ/', 'zh': 'n. 奶牛'}, 'to': {'en': 'beef', 'ipa': '/biːf/', 'zh': 'n. 牛肉'}}]},
        {'id': 'number-ordinal', 'zh': '数字和顺序', 'emoji': '🔢', 'note': '整十把 y 换成 ieth。', 'from': '数字', 'to': '顺序',
         'pairs': [{'from': {'en': 'one', 'ipa': '/wʌn/', 'zh': 'num. 一'},
                    'to': {'en': 'first', 'ipa': '/fɜːst/', 'zh': 'num. 第一', 'tag': '1st'}},
                   {'from': {'en': 'pig', 'ipa': '/pɪɡ/', 'zh': 'n. 猪'}, 'to': {'en': 'piglet', 'ipa': '/ˈpɪɡlət/', 'zh': 'n. 小猪'},
                    'note': '小猪。'}]},
    ]}


def pig_pair(**changes):
    return {'from': {'en': 'pig', 'ipa': '/pɪɡ/', 'zh': 'n. 猪', **changes},
            'to': {'en': 'pork', 'ipa': '/pɔːk/', 'zh': 'n. 猪肉'}}


class CounterpartValidationTests(SimpleTestCase):
    def test_sample_and_published_source_pass(self):
        validate(sample())
        validate(json.loads(SOURCE.read_text(encoding='utf-8')))

    def test_invalid_data_is_rejected(self):
        def changed(**fields):
            data = sample()
            data['groups'][0].update(fields)
            return data

        def replace_pair(pair, **fields):
            def build():
                data = sample()
                data['groups'][0]['pairs'][0] = {**pair, **fields}
                return data
            return build

        def drop_note():
            data = sample()
            del data['groups'][0]['note']
            return data

        twice = sample()['groups'][0]
        cases = [
            ('版本', lambda: {'schema_version': 2, 'groups': sample()['groups']}),
            ('对应组的字段', drop_note),
            ('对应组的字段', lambda: changed(notes='多余字段')),
            ('对应组 ID 无效或重复', lambda: {'schema_version': 1, 'groups': [twice, twice]}),
            ('对应组 ID 无效或重复', lambda: changed(id='Animal Meat')),
            ('对应组 animal-meat 的 note', lambda: changed(note='')),
            ('两侧名称相同', lambda: changed(to='动物')),
            ('至少两组对应', lambda: changed(pairs=[pig_pair()])),
            ('对应的字段', replace_pair({**pig_pair(), 'tip': '多余的'})),
            ('拼写', replace_pair(pig_pair(en='Pig'))),
            ('音标', replace_pair(pig_pair(ipa='pɪɡ'))),
            ('释义', replace_pair(pig_pair(zh='n. pig'))),
            ('图示', replace_pair(pig_pair(emoji='🐷' * 11))),
            ('缩写', replace_pair(pig_pair(tag='第一'))),
            ('词的格式', replace_pair({'from': {'en': 'pig', 'zh': 'n. 猪'}, 'to': pig_pair()['to']})),
            ('对应说明', replace_pair({**pig_pair(), 'note': ''})),
            ('同一个词对应多次', lambda: changed(pairs=[pig_pair(), {'from': pig_pair()['from'],
                                                                     'to': {'en': 'ham', 'ipa': '/hæm/', 'zh': 'n. 火腿'}}])),
            ('对应重复', lambda: {'schema_version': 1, 'groups': [twice, {**sample()['groups'][1], 'pairs': twice['pairs']}]}),
        ]
        for message, build in cases:
            with self.subTest(message=message, data=build()):
                with self.assertRaisesMessage(ImproperlyConfigured, message):
                    validate(build())

    def test_published_groups_cover_the_scene_words(self):
        groups = load_groups()
        self.assertEqual([(group['id'], len(group['pairs'])) for group in groups],
                         [('animal-meat', 7), ('number-ordinal', 28)])
        rows = build_rows(groups)
        self.assertEqual([(row['label'], row['side']['en']) for row in rows['pig']], [('肉', 'pork')])
        self.assertEqual([(row['label'], row['side']['en']) for row in rows['beef']], [('动物', 'cow')])
        self.assertEqual([(row['label'], row['side']['en'], row['side']['zh']) for row in rows['duck']], [('肉', 'duck', 'n. 鸭肉')])
        self.assertEqual([(row['label'], row['side']['en'], row['side']['tag']) for row in rows['hundred']],
                         [('顺序', 'hundredth', '100th')])
        for en in ('cow', 'sheep', 'chicken', 'fish', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine',
                   'ten', 'eleven', 'twelve', 'thirteen', 'fifteen', 'twenty'):
            self.assertIn(en, rows, en)


class CounterpartStateTests(SimpleTestCase):
    def test_word_in_two_groups_keeps_group_order_and_others_are_skipped(self):
        rows = build_rows(sample()['groups'])
        self.assertEqual([(row['group'], row['label'], row['side']['en']) for row in rows['pig']],
                         [('animal-meat', '肉', 'pork'), ('number-ordinal', '顺序', 'piglet')])
        self.assertEqual([(row['group'], row['label'], row['side']['en']) for row in rows['beef']], [('animal-meat', '动物', 'cow')])
        self.assertEqual([(row['group'], row['label'], row['side']['en']) for row in rows['first']], [('number-ordinal', '数字', 'one')])
        self.assertEqual(sorted(rows), ['beef', 'cow', 'first', 'one', 'pig', 'piglet', 'pork'])

    def test_same_spelling_pair_is_labelled_once_pointing_right(self):
        same = {'schema_version': 1, 'groups': [{**sample()['groups'][0], 'pairs': [
            {'from': {'en': 'chicken', 'ipa': '/ˈtʃɪkɪn/', 'zh': 'n. 鸡'}, 'to': {'en': 'chicken', 'ipa': '/ˈtʃɪkɪn/', 'zh': 'n. 鸡肉'}},
            {'from': {'en': 'duck', 'ipa': '/dʌk/', 'zh': 'n. 鸭子'}, 'to': {'en': 'duck', 'ipa': '/dʌk/', 'zh': 'n. 鸭肉'}}]}]}
        validate(same)
        rows = build_rows(same['groups'])
        self.assertEqual([(key, rows[key][0]['label'], rows[key][0]['side']['zh']) for key in rows],
                         [('chicken', '肉', 'n. 鸡肉'), ('duck', '肉', 'n. 鸭肉')])

    def test_page_words_get_rows_and_state_never_shares_the_cached_groups(self):
        words = [{'en': 'pig', 'scenario': '9'}, {'en': 'Beef', 'scenario': '5'}, {'en': 'cat', 'scenario': '9'}]
        state = {'words': words}
        add_counterparts(state)
        self.assertEqual([(row['label'], row['side']['en']) for row in words[0]['counterparts']], [('肉', 'pork')])
        self.assertEqual([(row['label'], row['side']['en']) for row in words[1]['counterparts']], [('动物', 'cow')])
        self.assertNotIn('counterparts', words[2])
        self.assertEqual([group['id'] for group in state['counterparts']], ['animal-meat', 'number-ordinal'])
        state['counterparts'][0]['pairs'][0]['to']['zh'] = '被页面改写'
        again = {'words': []}
        add_counterparts(again)
        self.assertEqual(again['counterparts'][0]['pairs'][0]['to']['zh'], 'n. 猪肉')


class CounterpartPageTests(TestCase):
    def test_page_lists_groups_in_sidebar_and_state_but_not_in_the_write_api(self):
        response = self.client.get('/words/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-topic="对应词"')
        self.assertContains(response, 'data-counterpart="animal-meat"')
        self.assertContains(response, 'data-counterpart="number-ordinal"')
        self.assertEqual([(group['id'], group['zh'], group['total']) for group in response.context['counterpart_groups']],
                         [('animal-meat', '动物和肉', 7), ('number-ordinal', '数字和顺序', 28)])
        self.assertEqual(len(response.context['state']['counterparts']), 2)
        self.assertNotIn('counterparts', self.client.get('/words/api/state/').json())
