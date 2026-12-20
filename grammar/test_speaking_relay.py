import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase

from . import speaking_relay as relay


class SpeakingRelayTests(SimpleTestCase):
    photos = {key: {'id': key, 'src': f'english_speaking/photos/{key}.jpg', 'alt': key, 'caption': key}
              for key in ('gate', 'coach', 'library')}

    def test_quote_and_report_keep_the_same_listener_and_message(self):
        frames = relay.prepare_relay(self.photos)['activity']['frames']
        expected = {
            'gate': ('Meet at the gate.', 'to', 'meet at the gate', '到校门口集合'),
            'coach': ('Warm up first.', 'to', 'warm up first', '先热身'),
            'library': ("Don't run in the library.", 'not to', 'run in the library', '别在图书馆里跑'),
        }
        self.assertEqual(frames.keys(), expected.keys())
        for scene, (command, link, action, meaning) in expected.items():
            for who, name in (('us', '我们'), ('me', '我'), ('the team', '全队')):
                with self.subTest(scene=scene, who=who):
                    pair = frames[scene]['pairs'][who]
                    self.assertEqual(pair['direct']['en'], f'Mr Li said to {who}, "{command}"')
                    self.assertEqual(pair['direct']['zh'], f'李老师对{name}说：“{meaning}。”')
                    self.assertEqual(pair['tiles'], ['told', who, link, action])
                    self.assertEqual(pair['report']['en'], 'Mr Li ' + ' '.join(pair['tiles']) + '.')
                    self.assertEqual(pair['report']['zh'], f'李老师叫{name}{meaning}。')

    def test_static_page_contains_all_nine_contrasts(self):
        html = render_to_string('english_speaking/_relay.html', {'relay': relay.prepare_relay(self.photos)})
        for key in self.photos:
            self.assertIn(f'href="#credit-{key}"', html)
        fallback = html.split('<noscript>', 1)[1].split('</noscript>', 1)[0]
        self.assertEqual(fallback.count('<strong>said</strong>'), 9)
        self.assertEqual(fallback.count('<strong>told</strong>'), 9)
        self.assertIn('the team not to run in the library.', fallback)
        self.assertIn('李老师叫我先热身。', fallback)

    def test_missing_photo_bad_command_or_lost_negative(self):
        with self.assertRaisesMessage(ImproperlyConfigured, '缺少照片'):
            relay.prepare_relay({})
        for mutate in (
            lambda data: data['people'].pop('us'),
            lambda data: data['people'].update(me='我们'),
            lambda data: data['hints'].pop('not to'),
            lambda data: data['scenes'].pop('coach'),
            lambda data: data['scenes']['gate'].update(action='meets at the gate'),
            lambda data: data['scenes']['coach'].update(action='to warm up first'),
            lambda data: data['scenes']['library'].update(negative=False),
            lambda data: data['scenes']['library'].update(zh='别跑'),
            lambda data: data['scenes']['library'].update(why='漏了否定词。'),
        ):
            data = json.loads(relay.DATA_PATH.read_text(encoding='utf-8'))
            mutate(data)
            with self.assertRaises(ImproperlyConfigured):
                relay._prepare(data, self.photos)
