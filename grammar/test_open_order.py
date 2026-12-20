import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase

from . import open_order


class OpenOrderTests(SimpleTestCase):
    def setUp(self):
        self.photos = {key: {'id': key, 'src': f'{key}.jpg', 'caption': '原图注'} for key in open_order.ITEMS}

    def test_word_blocks_produce_all_and_only_the_three_orders(self):
        scenes = open_order.prepare_order(self.photos)['scenes']
        self.assertEqual([s['id'] for s in scenes], ['lamp', 'lights', 'fan', 'radio'])
        for scene, expected in zip(scenes, [
            ('Turn on the lamp.', 'Turn the lamp on.', 'Turn it on.'),
            ('Turn off the lights.', 'Turn the lights off.', 'Turn them off.'),
            ('Turn off the fan.', 'Turn the fan off.', 'Turn it off.'),
            ('Turn on the radio.', 'Turn the radio on.', 'Turn it on.'),
        ]):
            answers = scene['answers']
            self.assertEqual(tuple(line['en'] for line in answers), expected)
            self.assertEqual([line['id'] for line in answers], ['end', 'middle', 'pronoun'])
            self.assertEqual(scene['photo']['id'], scene['id'])
            self.assertEqual(scene['photo']['caption'], scene['caption'])
            self.assertEqual(self.photos[scene['id']]['caption'], '原图注')
            self.assertEqual(set(scene['blocks']), {'noun', 'it', 'them', 'on', 'off'})
            for line in answers:
                left, right = line['sequence'].split()
                self.assertEqual(line['en'], f"Turn {scene['blocks'][left]} {scene['blocks'][right]}.")
                self.assertEqual(line['before'] + line['word'] + line['after'], line['en'])
                self.assertNotIn(right, ('it', 'them'))
        self.assertEqual(scenes[1]['answers'][-1]['zh'], '把它们关掉。')

    def test_plain_html_keeps_all_examples_and_credits(self):
        order = open_order.prepare_order(self.photos)
        html = render_to_string('english_open/_order.html', {'order': order})
        self.assertEqual(html.count('data-order-game hidden'), 4)
        self.assertEqual(html.count('data-sp-say='), 12)
        for scene in order['scenes']:
            self.assertIn(f'id="order-{scene["id"]}"', html)
            self.assertIn(f'href="#credit-{scene["id"]}"', html)
            for line in scene['answers']:
                self.assertIn(f'data-sp-say="{line["en"]}"', html)
                self.assertIn(f'data-order-sequence="{line["sequence"]}">', html)
                self.assertIn(f'<strong>{line["word"]}</strong>', html)

    def test_reject_missing_or_inconsistent_scenes(self):
        for change, message in [
            (lambda d: d.pop('intro'), '说明或小结'),
            (lambda d: d['hints'].pop('position'), '代词提示'),
            (lambda d: d['scenes'].pop(1), '多盏灯'),
            (lambda d: d['scenes'][2].update(id='radio'), '风扇'),
            (lambda d: d['scenes'][3].pop('caption'), '情境说明'),
            (lambda d: d['scenes'][0].update(action='open'), '开关动作'),
            (lambda d: [s.update(action='turn-on') for s in d['scenes']], '同时练习开和关'),
        ]:
            data = json.loads(open_order.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                open_order._prepare(data, self.photos)
        with self.assertRaisesMessage(ImproperlyConfigured, '没有对应照片'):
            open_order.prepare_order({})
