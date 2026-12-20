import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase

from . import wear_order


class WearOrderTests(SimpleTestCase):
    def setUp(self):
        self.photos = {name: {'id': name, 'src': f'{name}.jpg'} for name in wear_order.ITEMS}

    def test_nouns_fit_both_slots_but_pronouns_only_fit_in_the_middle(self):
        scenes = wear_order.prepare_order(self.photos)['scenes']
        self.assertEqual([scene['id'] for scene in scenes], ['coat', 'gloves', 'boots', 'hat'])
        for scene, expected in zip(scenes, [
            ('Put your coat on.', 'Put on your coat.', 'Put it on.'),
            ('Take your gloves off.', 'Take off your gloves.', 'Take them off.'),
            ('Put your boots on.', 'Put on your boots.', 'Put them on.'),
            ('Take your hat off.', 'Take off your hat.', 'Take it off.'),
        ]):
            self.assertEqual(scene['photo']['id'], scene['id'])
            self.assertEqual(scene['photo']['caption'], scene['caption'])
            self.assertNotIn('caption', self.photos[scene['id']])
            answers = scene['answers']
            self.assertEqual([line['id'] for line in answers], ['middle', 'end', 'pronoun'])
            self.assertEqual(tuple(line['en'] for line in answers), expected)
            self.assertEqual([line['word'] for line in answers], [scene['noun'], scene['noun'], scene['pronoun']])

    def test_all_sentences_are_readable_and_only_valid_orders_have_audio(self):
        order = wear_order.prepare_order(self.photos)
        html = render_to_string('english_wear/_order.html', {'order': order})
        self.assertIn('id="order"', html)
        self.assertEqual(html.count('data-order-game hidden'), 4)
        self.assertEqual(html.count('data-sp-say='), 12)
        for scene in order['scenes']:
            self.assertIn(f'id="order-{scene["id"]}"', html)
            for line in scene['answers']:
                self.assertIn(f'data-order-answer="{line["id"]}">', html)
                self.assertIn(f'data-sp-say="{line["en"]}"', html)
                self.assertIn(f'<strong>{line["word"]}</strong>', html)

    def test_reject_missing_or_inconsistent_order_data(self):
        for change, error in [
            (lambda d: d.pop('tip'), '说明或提示'),
            (lambda d: d['scenes'].reverse(), '外套、手套、靴子和帽子'),
            (lambda d: d['scenes'][0].update(action='wear'), '穿脱动作'),
            (lambda d: d['scenes'][0].pop('caption'), '图注'),
            (lambda d: d['scenes'][0].update(action='take-off'), '同时覆盖'),
            (lambda d: d['scenes'][0].update(short='把它们穿上。'), '对应衣物和代词'),
            (lambda d: d['scenes'][1].update(short='把它脱下来。'), '对应衣物和代词'),
        ]:
            data = json.loads(wear_order.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(error=error), self.assertRaisesMessage(ImproperlyConfigured, error):
                wear_order._prepare(data, self.photos)
        with self.assertRaisesMessage(ImproperlyConfigured, '没有对应照片'):
            wear_order.prepare_order({})
