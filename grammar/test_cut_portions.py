import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import cut_portions


class CutPortionsTests(SimpleTestCase):
    def setUp(self):
        self.photos = {key: {'id': key, 'src': f'{key}.jpg', 'caption': '主课图注'} for key in cut_portions.SCENES}

    def test_action_and_number_are_separate(self):
        scenes = cut_portions.prepare_portions(self.photos)['scenes']
        self.assertEqual([s['id'] for s in scenes], ['bread', 'cake', 'pizza', 'half'])
        expected = {
            'bread': ('slice', 'a slice of', 'two slices of'),
            'cake': ('into six pieces', 'a piece of', 'two pieces of'),
            'pizza': ('into eight slices', 'one slice', 'two slices'),
            'half': ('in half', 'one half', 'both halves'),
        }
        for scene in scenes:
            key = scene['id']
            self.assertEqual(scene['photo']['caption'], scene['caption'])
            self.assertEqual(self.photos[key]['caption'], '主课图注')
            answers = dict(zip(('action', 'one', 'two'), expected[key]))
            self.assertCountEqual([q['id'] for q in scene['questions']], list(answers))
            positions = set()
            for q in scene['questions']:
                self.assertEqual(q['word'], answers[q['id']])
                self.assertEqual(q['en'], q['before'] + q['word'] + q['after'])
                self.assertCountEqual([(c['id'], c['text']) for c in q['choices']], answers.items())
                self.assertEqual(len({c['meaning'] for c in q['choices']}), 3)
                positions.add([c['id'] for c in q['choices']].index(q['id']))
            self.assertEqual(positions, {0, 1, 2})
        self.assertIn('two slices are left.', scenes[2]['questions'][1]['en'])
        self.assertIn('one slice is left.', scenes[2]['questions'][2]['en'])

    def test_plain_examples_speech_and_credits(self):
        portions = cut_portions.prepare_portions(self.photos)
        html = render_to_string('english_cut/_portions.html', {'portions': portions})
        self.assertIn('data-portion-controls hidden', html)
        self.assertEqual(html.count('data-portion-game hidden'), 12)
        self.assertEqual(html.count('<div data-portion-answer>'), 12)
        self.assertEqual(html.count('data-portion-pick='), 36)
        self.assertEqual(html.count('data-sp-say='), 12)
        for scene in portions['scenes']:
            self.assertIn(f'id="portions-{scene["id"]}"', html)
            self.assertIn(f'href="#credit-{scene["id"]}"', html)
            self.assertIn(scene['tip'], html)
            for q in scene['questions']:
                self.assertIn(f'data-sp-say="{escape(q["en"])}"', html)
                self.assertIn(f'<strong>{q["word"]}</strong>', html)
                self.assertIn(q['zh'], html)
                self.assertIn(q['hint'], html)

    def test_incomplete_repeated_or_conflicting_data_rejected(self):
        for change, message in [
            (lambda d: d.pop('intro'), '导语和小结'),
            (lambda d: d['scenes'][0].pop('caption'), '缺少名称'),
            (lambda d: d['scenes'][1].update(id='pizza'), '四组实景'),
            (lambda d: d['scenes'][0]['lines'].pop(), '各练一次'),
            (lambda d: d['scenes'][1]['lines'][0].update(id='two'), '各练一次'),
            (lambda d: d['scenes'][0]['lines'][0].pop('zh'), '任务、例句或提示'),
            (lambda d: d['scenes'][0]['lines'][0].update(en='I ate a slice of bread.'), '唯一且对应的词块'),
            (lambda d: d['scenes'][1]['lines'][1].update(en='I ate two piece of cake.'), '唯一且对应的词块'),
            (lambda d: d['scenes'][2]['lines'][2].update(en='I ate one slice and saved one slice.'),
             '唯一且对应的词块'),
            (lambda d: d['scenes'][3]['lines'][2].update(en='Both halfs are here.'), '唯一且对应的词块'),
            (lambda d: d['scenes'][1]['lines'][0].update(meaning=d['scenes'][1]['lines'][1]['meaning']), '错项提示'),
        ]:
            data = json.loads(cut_portions.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                cut_portions._prepare(data, self.photos)
        with self.assertRaisesMessage(ImproperlyConfigured, '没有对应照片'):
            cut_portions.prepare_portions({})
