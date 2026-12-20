import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import directions_report


class DirectionsReportTests(SimpleTestCase):
    def setUp(self):
        self.photos = {key: {'id': key, 'src': f'english_directions/photos/{key}.jpg',
                             'alt': '实景说明', 'caption': '主课提问'} for key in directions_report.SCENES}

    def test_each_command_has_two_reports_and_distinct_hints(self):
        report = directions_report.prepare_report(self.photos)
        self.assertEqual(report['total'], 6)
        for scene, forms, place in zip(report['scenes'], [
            ('cross', 'crosses', 'crossed'), ('pass', 'passes', 'passed'), ('stop', 'stops', 'stopped'),
        ], ['the street', 'the bakery', 'at the fountain'], strict=True):
            self.assertEqual(scene['command']['en'], f'{forms[0].capitalize()} {place}.')
            self.assertEqual(scene['photo']['caption'], '实景说明')
            self.assertEqual(self.photos[scene['id']]['caption'], '主课提问')
            self.assertEqual([row['en'] for row in scene['rows']], [
                f'Mia {forms[1]} {place} every morning.', f'Mia {forms[2]} {place} yesterday morning.',
            ])
            for row in scene['rows']:
                self.assertEqual([c['word'] for c in row['choices'] if not c['hint']], [row['word']])
                self.assertEqual({c['word'] for c in row['choices']}, set(forms))
                self.assertEqual(len({c['hint'] for c in row['choices']}), 3)

    def test_scriptless_commands_reports_and_photos(self):
        report = directions_report.prepare_report(self.photos)
        html = render_to_string('english_directions/_report.html', {'report': report})
        self.assertEqual(html.count('data-report-try hidden'), 6)
        self.assertEqual(html.count('<div data-report-answer>'), 6)
        self.assertEqual(html.count('data-report-pick='), 18)
        self.assertEqual(html.count('data-hint=""'), 6)
        self.assertEqual(html.count('data-sp-say='), 9)
        for scene in report['scenes']:
            self.assertIn(f'id="report-{scene["id"]}"', html)
            self.assertIn(f'href="#credit-{scene["id"]}"', html)
            self.assertIn(escape(scene['compare']), html)
            for line in [scene['command'], *scene['rows']]:
                self.assertIn(f'data-sp-say="{escape(line["en"])}"', html)
                self.assertIn(f'<strong>{line["word"]}</strong>', html)
                self.assertIn(escape(line['zh']), html)
            for row in scene['rows']:
                self.assertIn(f'data-report-pick="{row["word"]}" data-hint=""', html)
                for choice in row['choices']:
                    self.assertIn(f'data-hint="{escape(choice["hint"])}"', html)

    def test_rejects_mismatched_landmarks_subjects_and_incomplete_rows(self):
        for change, message in [
            (lambda d: d.update(subject='we'), '英文人名'),
            (lambda d: d['scenes'].reverse(), '三组实景'),
            (lambda d: d['scenes'][0].update(place='the bakery'), '地点与指令'),
            (lambda d: d['scenes'][2].update(place='walk to the fountain'), '唯一的目标动词'),
            (lambda d: d['scenes'][1].pop('command_zh'), '缺少讲解'),
            (lambda d: d['scenes'][2].pop('usual'), '译文和两条'),
            (lambda d: d['scenes'][1]['past'].pop('time_hint'), '译文和两条'),
            (lambda d: d['scenes'][0]['past'].update(base_hint=d['scenes'][0]['past']['time_hint']), '两条不同'),
            (lambda d: d['scenes'][2]['past'].update(zh=d['scenes'][2]['usual']['zh']), '区分平时和昨天'),
        ]:
            data = json.loads(directions_report.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                directions_report._prepare(data, self.photos)
