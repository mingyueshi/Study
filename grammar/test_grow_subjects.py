import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import grow_subjects


class GrowSubjectsTests(SimpleTestCase):
    def setUp(self):
        self.photos = {key: {'id': key, 'src': f'{key}.jpg', 'alt': '只描述实景', 'caption': '词卡图注'}
                       for key in grow_subjects.FORMS}

    def test_each_crop_moves_to_the_front_of_the_second_sentence(self):
        subjects = grow_subjects.prepare_subjects(self.photos)
        self.assertEqual(subjects['total'], 6)
        self.assertEqual([[row['en'] for row in scene['rows']] for scene in subjects['scenes']], [
            ['Farmers grow rice in these fields.', 'Rice grows in these fields.'],
            ['We pick these strawberries by hand.', 'These strawberries are picked by hand.'],
            ['We harvested the potatoes yesterday.', 'The potatoes were harvested yesterday.'],
        ])
        for scene in subjects['scenes']:
            self.assertEqual(scene['photo']['caption'], '只描述实景')
            self.assertEqual(self.photos[scene['id']]['caption'], '词卡图注')
            for row in scene['rows']:
                self.assertEqual([choice['text'] for choice in row['choices'] if not choice['hint']], [row['word']])
                self.assertEqual(row['before'] + row['word'] + row['after'], row['en'])

    def test_photos_and_complete_sentences_are_readable_without_javascript(self):
        subjects = grow_subjects.prepare_subjects(self.photos)
        html = render_to_string('english_grow/_subjects.html', {'subjects': subjects})
        self.assertEqual(html.count('data-subject-try hidden'), 6)
        self.assertEqual(html.count('data-subject-pick='), 12)
        self.assertEqual(html.count('<div data-subject-answer class='), 6)
        for scene in subjects['scenes']:
            self.assertIn(f'id="subjects-{scene["id"]}"', html)
            self.assertIn(f'href="#credit-{scene["id"]}"', html)
            self.assertIn(escape(scene['compare']), html)
            for row in scene['rows']:
                self.assertIn(f'data-sp-say="{escape(row["en"])}"', html)
                self.assertIn(f'<strong>{row["word"]}</strong>', html)
                self.assertIn(escape(row['zh']), html)
                self.assertIn(f'data-subject-pick="{row["word"]}" data-hint=""', html)

    def test_invalid_subjects_forms_and_missing_teaching_text_rejected(self):
        for change, error in [
            (lambda scenes: scenes.pop(), '三组实景'),
            (lambda scenes: scenes[0].pop('compare'), '共同句尾或对照'),
            (lambda scenes: scenes[0]['crop'].update(subject='Corn'), '分别从人和作物说起'),
            (lambda scenes: scenes[0]['person'].update(answer='grows'), '词形与主语不符'),
            (lambda scenes: scenes[1]['person'].pop('hint'), '不同的提示'),
            (lambda scenes: scenes[1]['crop'].update(answer='is picked'), '词形与主语不符'),
            (lambda scenes: scenes[2]['crop'].update(answer='are harvested'), '词形与主语不符'),
            (lambda scenes: scenes[2].update(ending='and picked berries.'), '唯一的目标动词'),
        ]:
            source = json.loads(grow_subjects.DATA_PATH.read_text(encoding='utf-8'))
            change(source['scenes'])
            with self.subTest(error=error), self.assertRaisesMessage(ImproperlyConfigured, error):
                grow_subjects._prepare(source, self.photos)
