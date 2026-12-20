import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase

from . import go_builder


class GoBuilderTests(SimpleTestCase):
    def setUp(self):
        self.photos = {key: {'src': f'english_go/photos/{key}.jpg', 'alt': key}
                       for key in (*go_builder.DESTINATIONS, *go_builder.ACTIVITIES, 'bus', 'bike')}

    def test_subject_time_and_no_script_examples(self):
        builder = go_builder.prepare_builder(self.photos)
        for subject, frames in builder['frames'].items():
            self.assertEqual(frames['often']['verb'], 'goes' if subject in ('He', 'She') else 'go')
            self.assertEqual(frames['yesterday']['verb'], 'went')
            self.assertEqual(frames['tomorrow']['verb'], 'will go')
        html = render_to_string('english_go/_builder.html', {'builder': builder})
        self.assertIn('data-builder-controls hidden', html)
        for sentence in ('I often go to school by bus.', 'She often goes to school by bus.',
                         'She went to school by bus yesterday.', 'She will go to school by bus tomorrow.'):
            self.assertIn(f'data-go-say="{sentence}"', html)
        self.assertIn('她昨天坐公交车去上学了。', html)
        self.assertEqual(html.count('name="go-subject"'), 6)
        self.assertEqual(html.count('name="go-time"'), 3)

    def test_only_destinations_accept_transport(self):
        builder = go_builder.prepare_builder(self.photos)
        activities = {place['id'] for place in builder['places'] if place['activity']}
        self.assertEqual(activities, {'swim', 'walk', 'camp', 'picnic'})
        self.assertEqual({row['id']: row.get('photo') for row in builder['via']},
                         {'bus': 'bus', 'bike': 'bike', 'foot': 'walk', 'none': None})
        html = render_to_string('english_go/_builder.html', {'builder': builder})
        self.assertEqual(html.count(' data-activity'), 4)
        for key in self.photos:
            self.assertIn(f'href="#credit-{key}"', html)

    def test_rejects_missing_images_or_mismatched_slots(self):
        for key in ('camp', 'bike'):
            with self.subTest(key=key), self.assertRaisesMessage(ImproperlyConfigured, f'缺照片 {key}'):
                go_builder.prepare_builder({k: v for k, v in self.photos.items() if k != key})
        for group, index, change in (
            ('subjects', 1, {'id': 'I'}), ('times', 2, {'zh': ''}),
            ('places', 0, {'en': 'to the school'}), ('places', 2, {'en': 'to home'}),
            ('places', 4, {'en': 'to swimming'}), ('via', 2, {'en': 'by foot'}),
            ('via', 3, {'zh': '坐船'}),
        ):
            data = json.loads(go_builder.DATA_PATH.read_text(encoding='utf-8'))
            data[group][index].update(change)
            with self.subTest(change=change), self.assertRaises(ImproperlyConfigured):
                go_builder._prepare(data, self.photos)
