import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import cook_menu


class CookMenuTests(SimpleTestCase):
    def setUp(self):
        self.photos = {key: {'id': key, 'src': f'english_cook/photos/{key}.jpg',
                             'alt': '照片说明', 'caption': '正文提问'} for key in cook_menu.SCENES}

    def test_requests_and_orders_share_food_and_verb(self):
        menu = cook_menu.prepare_menu(self.photos)
        self.assertEqual(menu['total'], 8)
        cases = [
            ('eggs', 'boil', 'boiled', 'boiling', 'an egg', 'a boiled egg'),
            ('fried', 'fry', 'fried', 'frying', 'an egg', 'a fried egg'),
            ('buns', 'steam', 'steamed', 'steaming', 'some buns', 'some steamed buns'),
            ('baked', 'bake', 'baked', 'baking', 'a potato', 'a baked potato'),
        ]
        for scene, (key, base, participle, ing, food, order) in zip(menu['scenes'], cases, strict=True):
            self.assertEqual(scene['photo']['id'], key)
            self.assertEqual(scene['photo']['caption'], '照片说明')
            self.assertEqual(self.photos[key]['caption'], '正文提问')
            self.assertEqual(scene['dish']['en'], order.split(' ', 1)[1])
            self.assertEqual(scene['dish']['zh'], scene['label'])
            self.assertEqual(scene['serving']['en'], order)
            self.assertEqual(scene['serving']['zh'], ('几个' if key == 'buns' else '一个') + scene['label'])
            action, request = scene['rows']
            self.assertEqual(action['en'], f'Can you {base} {food} for me?')
            self.assertEqual(request['en'], f"I'd like {order}, please.")
            for row, word in [(action, base), (request, participle)]:
                self.assertEqual(row['word'], word)
                self.assertEqual([c['word'] for c in row['choices'] if not c['hint']], [word])
                self.assertEqual({c['word'] for c in row['choices']}, {base, participle, ing})
                self.assertEqual(len({c['hint'] for c in row['choices']}), 3)

    def test_scriptless_pairs_and_completed_menu(self):
        menu = cook_menu.prepare_menu(self.photos)
        html = render_to_string('english_cook/_menu.html', {'menu': menu})
        self.assertEqual(html.count('data-menu-try hidden'), 8)
        self.assertEqual(html.count('<div data-menu-answer>'), 8)
        self.assertEqual(html.count('data-menu-pick='), 24)
        self.assertEqual(html.count('data-hint=""'), 8)
        self.assertEqual(html.count('data-sp-say='), 12)
        self.assertIn('<ul data-menu-list>', html)
        self.assertIn('data-menu-order hidden', html)
        for scene in menu['scenes']:
            self.assertIn(f'id="menu-{scene["id"]}"', html)
            self.assertIn(f'href="#credit-{scene["id"]}"', html)
            self.assertIn(f'data-sp-say="{scene["dish"]["en"]}"', html)
            self.assertIn(f'data-serving="{scene["serving"]["en"]}"', html)
            self.assertIn(f'data-serving-zh="{scene["serving"]["zh"]}"', html)
            self.assertIn(escape(scene['compare']), html)
            for row in scene['rows']:
                self.assertIn(f'data-sp-say="{escape(row["en"])}"', html)
                self.assertIn(f'<strong>{row["word"]}</strong>', html)
                self.assertIn(escape(row['zh']), html)
                self.assertIn(f'data-menu-pick="{row["word"]}" data-hint=""', html)
                for choice in row['choices']:
                    self.assertIn(f'data-hint="{escape(choice["hint"])}"', html)

    def test_rejects_missing_dish_photo_or_incomplete_hint(self):
        for change, message in [
            (lambda d: d.pop('tip'), '引导和总结'),
            (lambda d: d['scenes'].reverse(), '四道菜'),
            (lambda d: d['scenes'][1].update(food='potato'), '对应的食物'),
            (lambda d: d['scenes'][0].pop('compare'), '菜名和对照'),
            (lambda d: d['scenes'][2].pop('action'), '缺少译文'),
            (lambda d: d['scenes'][1]['order'].pop('form_hint'), '两条不同'),
            (lambda d: d['scenes'][0]['order'].update(ing_hint=d['scenes'][0]['order']['form_hint']), '两条不同'),
            (lambda d: d['scenes'][3]['action'].update(zh=d['scenes'][3]['order']['zh']), '区分请人做菜和点菜'),
            (lambda d: d['scenes'][2]['order'].update(zh='请给我一个馒头。'), '保留数量与菜名'),
        ]:
            data = json.loads(cook_menu.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                cook_menu._prepare(data, self.photos)
        del self.photos['fried']
        with self.assertRaisesMessage(ImproperlyConfigured, '没有对应照片'):
            cook_menu.prepare_menu(self.photos)
