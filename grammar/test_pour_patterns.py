import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase

from . import pour_patterns


class PourPatternsTests(SimpleTestCase):
    def setUp(self):
        self.photos = {key: {'id': key, 'src': f'{key}.jpg', 'caption': '原图注'} for key in pour_patterns.VESSELS}

    def test_commands_share_the_words_but_switch_objects(self):
        scenes = pour_patterns.prepare_patterns(self.photos)['scenes']
        self.assertEqual([s['id'] for s in scenes], ['glass', 'bottle', 'cup', 'bucket'])
        for scene, (liquid, vessel, dest) in zip(scenes, [
            ('water', 'the glass', 'the sink'), ('juice', 'the bottle', 'the jug'),
            ('milk', 'the cup', 'the bowl'), ('water', 'the bucket', 'the watering can'),
        ]):
            self.assertEqual([q['en'] for q in scene['questions']], [
                f'Pour {liquid} into {vessel}.', f'Fill {vessel} with {liquid}.', f'Empty {vessel} into {dest}.',
            ])
            self.assertEqual(scene['photo']['id'], scene['id'])
            self.assertEqual(scene['photo']['caption'], scene['caption'])
            self.assertEqual(self.photos[scene['id']]['caption'], '原图注')
            for q in scene['questions']:
                options = dict(q['choices'])
                self.assertEqual(len(options), 2)
                self.assertEqual(set(q['prepositions']), {'into', 'with'})
                first = options.pop(q['first'])
                last, = options.values()
                self.assertEqual(q['en'], f"{q['id'].capitalize()} {first} {q['prep']} {last}.")
                self.assertEqual(q['en'], q['before'] + q['word'] + q['after'])
        self.assertEqual(scenes[-1]['questions'][-1]['zh'], '把水桶里的水全倒进浇水壶里。')

    def test_plain_html_keeps_all_sentences_and_photo_credits(self):
        patterns = pour_patterns.prepare_patterns(self.photos)
        html = render_to_string('english_pour/_patterns.html', {'patterns': patterns})
        self.assertEqual(html.count('data-pattern-game hidden'), 12)
        self.assertEqual(html.count('data-sp-say='), 12)
        for scene in patterns['scenes']:
            self.assertIn(f'id="patterns-{scene["id"]}"', html)
            self.assertIn(f'href="#credit-{scene["id"]}"', html)
            for q in scene['questions']:
                self.assertIn(f'data-sp-say="{q["en"]}"', html)
                self.assertIn(f'<strong>{q["word"]}</strong>', html)
                self.assertIn(f'data-first="{q["first"]}" data-prep="{q["prep"]}"', html)

    def test_reject_incomplete_or_ambiguous_commands(self):
        for change, message in [
            (lambda d: d.pop('tip'), '说明或小结'),
            (lambda d: d['hints']['empty'].pop('first'), '宾语或介词'),
            (lambda d: d['scenes'][2].update(id='glass'), '瓶子'),
            (lambda d: d['scenes'][0].pop('caption'), '情境'),
            (lambda d: d['scenes'][1].update(liquid='juice!'), '中英文词块'),
            (lambda d: d['scenes'][3].update(dest='bucket'), '容器和去处'),
        ]:
            data = json.loads(pour_patterns.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                pour_patterns._prepare(data, self.photos)
        with self.assertRaisesMessage(ImproperlyConfigured, '没有对应照片'):
            pour_patterns.prepare_patterns({})
