import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase

from . import senses_like


class SensesLikeTests(SimpleTestCase):
    def setUp(self):
        self.photos = {key: {'id': key, 'src': f'{key}.jpg'} for key in senses_like.VERBS}

    def test_same_subject_and_verb_with_two_different_complements(self):
        scenes = senses_like.prepare_like(self.photos)['scenes']
        self.assertEqual([scene['id'] for scene in scenes], ['cloud', 'bell', 'rose', 'soup', 'scarf'])
        for scene, (opening, adjective, noun) in zip(scenes, [
            ('This cloud looks ', 'fluffy', 'cotton candy'),
            ('This bell sounds ', 'loud', 'an alarm'),
            ('This rose smells ', 'fragrant', 'honey'),
            ('This soup tastes ', 'sour', 'vinegar'),
            ('This scarf feels ', 'soft', 'wool'),
        ]):
            self.assertEqual(scene['photo']['id'], scene['id'])
            self.assertNotIn('caption', self.photos[scene['id']])
            self.assertTrue(scene['photo']['caption'])
            self.assertEqual({row['kind']: row['en'] for row in scene['rows']}, {
                'adj': opening + adjective + '.',
                'noun': opening + 'like ' + noun + '.',
            })

    def test_all_ten_answers_are_readable_without_scripts_and_have_audio(self):
        lesson = senses_like.prepare_like(self.photos)
        html = render_to_string('english_senses/_like.html', {'like': lesson})
        self.assertIn('id="like"', html)
        self.assertEqual(html.count('data-like-try hidden'), 10)
        self.assertEqual(html.count('data-sp-say='), 10)
        self.assertEqual(html.count('data-like-answer>'), 10)
        for scene in lesson['scenes']:
            self.assertIn(f'id="like-{scene["id"]}"', html)
            for row in scene['rows']:
                self.assertIn(f'data-sp-say="{row["en"]}"', html)
                self.assertIn(f'<strong>{row["word"]}</strong>', html)

    def test_rejects_missing_or_inconsistent_descriptions(self):
        for change, error in [
            (lambda data: data.pop('tip'), '说明或提示'),
            (lambda data: data['scenes'].reverse(), '云、铃、玫瑰、汤和围巾'),
            (lambda data: data['scenes'][1].pop('caption'), '缺少名称或图注'),
            (lambda data: data['scenes'][2]['adj'].update(en='like fragrant'), '不带 like'),
            (lambda data: data['scenes'][3]['noun'].update(en='like vinegar'), '不带 like'),
            (lambda data: data['scenes'][4]['noun'].update(en='soft'), '不同的词块'),
            (lambda data: data['scenes'][0]['noun'].update(zh='这朵云看起来很蓬松。'), '特点和比喻'),
        ]:
            data = json.loads(senses_like.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(error=error), self.assertRaisesMessage(ImproperlyConfigured, error):
                senses_like._prepare(data, self.photos)
        with self.assertRaisesMessage(ImproperlyConfigured, '没有对应照片'):
            senses_like.prepare_like({})
