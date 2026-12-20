import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase

from . import bring_route


class BringRouteTests(SimpleTestCase):
    photos = {key: {'id': key, 'src': f'english_bring/photos/{key}.jpg', 'alt': key, 'caption': key}
              for key in ('dog', 'water', 'books')}

    def test_two_perspectives_share_a_subject_and_change_to_past_tense(self):
        scenes = bring_route.prepare_route(self.photos)['scenes']
        self.assertEqual([s['id'] for s in scenes], ['dog', 'water', 'books'])
        for scene in scenes:
            with self.subTest(scene=scene['id']):
                self.assertEqual(scene['photo'], self.photos[scene['id']])
                self.assertNotEqual(scene['start'], scene['end'])
                self.assertEqual([step['verb'] for step in scene['steps']], ['fetch', 'carry'])
                fetch, carry = [step['sentence'] for step in scene['steps']]
                self.assertEqual(fetch['before'], carry['before'])
                self.assertEqual((fetch['word'], carry['word']), ('fetched', 'carried'))
                for row in (fetch, carry):
                    self.assertEqual(row['en'], row['before'] + row['word'] + row['after'])
        self.assertEqual(scenes[0]['steps'][1]['sentence']['en'], 'My dog carried the ball in its mouth.')
        self.assertIn('two buckets', scenes[1]['steps'][1]['sentence']['en'])
        self.assertIn('from the desk', scenes[2]['steps'][0]['sentence']['en'])

    def test_initial_html_shows_all_three_completed_routes_before_script(self):
        route = bring_route.prepare_route(self.photos)
        html = render_to_string('english_bring/_route.html', {'route': route})
        self.assertEqual(html.count('data-step="2"'), 3)
        self.assertEqual(html.count('data-route-task hidden'), 3)
        self.assertEqual(html.count('<div data-route-summary>'), 3)
        self.assertEqual(html.count('data-sp-say='), 6)
        for scene in route['scenes']:
            self.assertIn(f'href="#credit-{scene["id"]}"', html)
            for step in scene['steps']:
                self.assertIn(f'data-sp-say="{step["sentence"]["en"]}"', html)
                self.assertIn(step['sentence']['zh'], html)

    def test_missing_photo_and_invalid_routes_are_rejected(self):
        with self.assertRaisesMessage(ImproperlyConfigured, '缺少照片'):
            bring_route.prepare_route({})
        for change in (
            lambda d: d['scenes'].pop('dog'),
            lambda d: d['scenes']['water'].update(start='水井'),
            lambda d: d['scenes']['books'].update(subject=''),
            lambda d: d['scenes']['books']['fetch'].pop('hint'),
            lambda d: d['scenes']['dog']['carry'].update(tail='carry a ball.'),
            lambda d: d['scenes']['dog'].update(carry=d['scenes']['dog']['fetch']),
        ):
            data = json.loads(bring_route.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.assertRaises(ImproperlyConfigured):
                bring_route._prepare(data, self.photos)
