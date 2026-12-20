import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase

from . import rise_changes


class RiseChangesTests(SimpleTestCase):
    def setUp(self):
        self.photos = {key: {'id': key, 'src': f'{key}.jpg', 'caption': '原图注'} for key in rise_changes.SCENES}

    def test_read_start_end_and_difference_from_the_same_values(self):
        scenes = rise_changes.prepare_changes(self.photos)['scenes']
        self.assertEqual([s['id'] for s in scenes], ['thermometer', 'river', 'price', 'balloon'])
        families = set()
        for scene, (start, end, difference) in zip(scenes, [(12, 20, 8), (8, 5, 3), (15, 10, 5), (30, 50, 20)]):
            self.assertEqual(scene['numbers'], sorted([start, end, difference]))
            self.assertEqual(scene['up'], end > start)
            self.assertEqual(scene['photo']['caption'], scene['caption'])
            self.assertEqual(self.photos[scene['id']]['caption'], '原图注')
            values = {q['id']: q['value'] for q in scene['questions']}
            self.assertEqual(values, {'from': start, 'to': end, 'by': difference})
            for q in scene['questions']:
                families.add(q['family'])
                self.assertEqual(q['en'], q['before'] + q['word'] + q['after'])
                self.assertEqual(q['word'], f"{q['id']} {q['value']}")
                self.assertIn(f"{q['value']} {scene['unit_zh']}", q['zh'])
        self.assertEqual(families, {'rise', 'raise', 'fall', 'lower', 'drop'})
        self.assertEqual([q['en'] for q in scenes[0]['questions']], [
            'The temperature rose from 12 to 20 degrees Celsius.',
            'The temperature rose to 20 degrees Celsius.',
            'The temperature rose by 8 degrees Celsius.',
        ])
        self.assertEqual(scenes[1]['questions'][0]['en'], 'The water level fell by 3 meters.')
        self.assertEqual(scenes[2]['questions'][2]['zh'], '店主把价格从 15 美元降到 10 美元。')

    def test_plain_html_keeps_all_sentences_and_photo_credits(self):
        changes = rise_changes.prepare_changes(self.photos)
        html = render_to_string('english_rise/_changes.html', {'changes': changes})
        self.assertEqual(html.count('data-change-game hidden'), 12)
        self.assertEqual(html.count('data-sp-say='), 12)
        self.assertEqual(html.count('data-change-prep='), 36)
        self.assertEqual(html.count('data-change-value='), 36)
        for result in ['20 − 12 = 8', '8 − 5 = 3', '15 − 10 = 5', '50 − 30 = 20']:
            self.assertIn(result, html)
        for scene in changes['scenes']:
            self.assertIn(f'id="changes-{scene["id"]}"', html)
            self.assertIn(f'href="#credit-{scene["id"]}"', html)
            for q in scene['questions']:
                self.assertIn(f'data-sp-say="{q["en"]}"', html)
                self.assertIn(f'<strong>{q["word"]}</strong>', html)
                self.assertIn(f'data-change-question="{q["id"]}" data-value="{q["value"]}"', html)

    def test_reject_inconsistent_or_ambiguous_values(self):
        for change, message in [
            (lambda d: d.pop('tip'), '说明和小结'),
            (lambda d: d['hints']['by'].pop('prep'), '介词或数字提示'),
            (lambda d: d['scenes'][2].update(id='river'), '四组数值'),
            (lambda d: d['scenes'][2].pop('caption'), '情境、单位或提示'),
            (lambda d: d['scenes'][0].update(start=True), '整数读数'),
            (lambda d: d['scenes'][0].update(end=24), '各不相同'),
            (lambda d: d['scenes'][1].update(end=7), '大于 1'),
            (lambda d: d['scenes'][2].update(direction='升'), '中文升降方向'),
            (lambda d: d['scenes'][3]['lines'][0].update(prep='to'), '各练一次'),
            (lambda d: d['scenes'][0]['lines'][1].update(en='The temperature fell'), '动词与变化方向'),
        ]:
            data = json.loads(rise_changes.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                rise_changes._prepare(data, self.photos)
        with self.assertRaisesMessage(ImproperlyConfigured, '没有对应照片'):
            rise_changes.prepare_changes({})
