import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import clean_methods


class CleanMethodsTests(SimpleTestCase):
    def setUp(self):
        self.photos = {key: {'id': key, 'src': f'{key}.jpg', 'alt': '实景说明', 'caption': '词卡提问'}
                       for key in clean_methods.SCENES}

    def test_two_answers_share_a_stem_and_emphasize_the_ending(self):
        methods = clean_methods.prepare_methods(self.photos)
        self.assertEqual(methods['total'], 6)
        self.assertEqual([[row['en'] for row in scene['rows']] for scene in methods['scenes']], [
            ['I got the mud off my hands with soap and water.', 'I got the mud off my hands by washing them.'],
            ['Mia removed the crumbs by wiping the table.', 'Mia removed the crumbs with a cloth.'],
            ['We cleared away the scraps of paper with a broom.', 'We cleared away the scraps of paper by sweeping the floor.'],
        ])
        for scene in methods['scenes']:
            self.assertEqual(scene['photo']['caption'], '实景说明')
            self.assertEqual(self.photos[scene['id']]['caption'], '词卡提问')
            for row in scene['rows']:
                self.assertEqual(row['before'], scene['stem'] + ' ')
                self.assertEqual(row['word'], row['ending'])
                self.assertEqual(row['before'] + row['word'] + row['after'], row['en'])

    def test_scriptless_questions_answers_photos_and_links(self):
        methods = clean_methods.prepare_methods(self.photos)
        html = render_to_string('english_clean/_methods.html', {'methods': methods})
        self.assertEqual(html.count('data-method-try hidden'), 6)
        self.assertEqual(html.count('data-method-pick='), 12)
        self.assertEqual(html.count('data-hint=""'), 6)
        self.assertEqual(html.count('<div data-method-answer class='), 6)
        for scene in methods['scenes']:
            self.assertIn(f'id="methods-{scene["id"]}"', html)
            self.assertIn(f'href="#credit-{scene["id"]}"', html)
            self.assertIn(escape(scene['compare']), html)
            for row in scene['rows']:
                self.assertIn(f'data-sp-say="{escape(row["question"])}"', html)
                self.assertIn(f'data-sp-say="{escape(row["en"])}"', html)
                self.assertIn(f'<strong>{row["word"]}</strong>', html)
                self.assertIn(escape(row['zh']), html)
                self.assertIn(f'data-method-pick="{row["role"]}" data-hint=""', html)
                self.assertIn(f'data-hint="{escape(row["hint"])}"', html)

    def test_rejects_wrong_forms_tools_and_missing_prompts(self):
        for change, message in [
            (lambda scenes: scenes.pop(), '三组实景'),
            (lambda scenes: scenes[0].pop('stem'), '共同句首'),
            (lambda scenes: scenes[0]['rows'].pop(), '各问一次'),
            (lambda scenes: scenes[0]['rows'][0].update(ending='with a broom'), 'with 和对应的物品'),
            (lambda scenes: scenes[0]['rows'][1].update(ending='by wash them'), 'by 和 washing'),
            (lambda scenes: scenes[1]['rows'][0].update(ending='with wiping the table'), 'by 和 wiping'),
            (lambda scenes: scenes[1]['rows'][1].pop('hint'), '问答或提示'),
            (lambda scenes: scenes[2]['rows'][1].update(ending='by sweeping and washing'), '唯一的目标动词'),
            (lambda scenes: scenes[2]['rows'][0].update(question='用什么工具？'), '英语问句'),
            (lambda scenes: scenes[2]['rows'][1].update(ask=scenes[2]['rows'][0]['ask']), '不能相同'),
        ]:
            data = json.loads(clean_methods.DATA_PATH.read_text(encoding='utf-8'))
            change(data['scenes'])
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                clean_methods._prepare(data, self.photos)
