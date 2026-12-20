import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase

from . import negation_builder as builder


class NegationBuilderTests(SimpleTestCase):
    photos = {'basketball': {'id': 'basketball', 'src': 'english_negation/photos/basketball.jpg',
                             'alt': '篮球场', 'caption': '谁在打球？'}}

    def test_time_and_person_change_the_right_part_of_each_sentence(self):
        activity = builder.prepare_builder(self.photos)['activity']
        frames = activity['frames']
        expected = {
            ('play', 'present'): ("doesn't play", "don't play", "don't play"),
            ('play', 'past'): ("didn't play",) * 3,
            ('be', 'present'): ("isn't", 'am not', "aren't"),
            ('be', 'past'): ("wasn't", "wasn't", "weren't"),
            ('can', 'present'): ("can't play",) * 3,
        }
        self.assertEqual({(mode, key) for mode, times in frames.items() for key in times}, set(expected))
        for (mode, key), words in expected.items():
            for name, word in zip(('She', 'I', 'They'), words):
                original, changed = (frames[mode][key][name][polarity] for polarity in ('yes', 'no'))
                with self.subTest(mode=mode, time=key, name=name):
                    self.assertEqual(changed['en'], f"{name} {word}{original['after']}")
                    self.assertEqual('yesterday' in changed['en'], key == 'past')
                    self.assertNotIn(word, activity['rules'][original['word']]['hints'])
        self.assertEqual(frames['play']['present']['She']['yes']['en'], 'She plays basketball on Sundays.')
        self.assertEqual(frames['play']['past']['They']['yes']['en'], 'They played basketball yesterday.')
        self.assertEqual(frames['be']['past']['I']['no']['zh'], '我昨天不在篮球场。')

    def test_static_contrasts_include_past_be_and_can(self):
        html = render_to_string('english_negation/_builder.html', {'builder': builder.prepare_builder(self.photos)})
        self.assertIn('href="#credit-basketball"', html)
        fallback = html.split('<noscript>', 1)[1].split('</noscript>', 1)[0]
        for verb in ('doesn&#x27;t play', 'didn&#x27;t play', 'wasn&#x27;t', 'weren&#x27;t', 'can&#x27;t play'):
            self.assertIn(verb, fallback)

    def test_rejects_broken_scenarios_and_hints(self):
        with self.assertRaisesMessage(ImproperlyConfigured, '缺篮球场照片'):
            builder.prepare_builder({})
        for mutate in (
            lambda data: data['people'].pop('She'),
            lambda data: data['modes']['can'].update(past={}),
            lambda data: data['modes']['play']['past'].update(end='basketball on Sundays.'),
            lambda data: data['modes']['be']['present'].pop('yes'),
            lambda data: data['rules'].pop('am'),
            lambda data: data['rules']['plays'].update(why='用 do。'),
            lambda data: data['rules']['played'].update(hints={"didn't play": "已经正确。", 'played': "再试试。"}),
            lambda data: data['rules']['are'].update(hints={'no': '再试试。', 'not': '再试试。'}),
        ):
            data = json.loads(builder.DATA_PATH.read_text(encoding='utf-8'))
            mutate(data)
            with self.assertRaises(ImproperlyConfigured):
                builder._prepare(data, self.photos)
