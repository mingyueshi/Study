import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import win_reports


class WinReportsTests(SimpleTestCase):
    def setUp(self):
        self.photos = {key: {'id': key, 'src': f'{key}.jpg', 'alt': '实景说明', 'caption': '原图注'}
                       for key in win_reports.SPORTS}

    def test_scoreboard_order_can_differ_from_report_order(self):
        expected = {
            'soccer': ('Reds', 2, 2, 'Blues'),
            'pingpong': ('Amy', 8, 11, 'Ben'),
            'tennis': ('Mia', 6, 4, 'Leo'),
            'hockey': ('Wolves', 1, 3, 'Foxes'),
            'volleyball': ('Hawks', 25, 21, 'Bears'),
            'basketball': ('Tigers', 45, 40, 'Lions'),
        }
        items = win_reports.prepare_reports(self.photos)['items']
        self.assertEqual([item['id'] for item in items], list(expected))
        for item in items:
            left, right = item['players']
            self.assertEqual((left, *item['score'], right), expected[item['id']])
            self.assertEqual([option['score'] for option in item['choices'] if not option['hint']], [item['score']])
            self.assertEqual(item['photo']['caption'], '实景说明')
            self.assertEqual(self.photos[item['id']]['caption'], '原图注')
        self.assertIn('Ben beat Amy eleven to eight', items[1]['en'])
        self.assertIn('lost to the Tigers by five points', items[5]['en'])

    def test_reports_have_transcripts_and_solutions_without_scripts(self):
        reports = win_reports.prepare_reports(self.photos)
        html = render_to_string('english_win/_reports.html', {'reports': reports})
        self.assertEqual(html.count('data-report-pick='), 18)
        self.assertEqual(html.count('data-report-script'), 6)
        self.assertEqual(html.count('data-report-answer'), 6)
        for item in reports['items']:
            self.assertIn(f'id="reports-{item["id"]}"', html)
            self.assertIn(f'href="#credit-{item["id"]}"', html)
            self.assertEqual(html.count(f'data-sp-say="{escape(item["en"])}"'), 2)
            self.assertIn(escape(item['zh']), html)
            self.assertIn(escape(item['why']), html)
            self.assertIn(f'data-report-pick="{item["score"][0]}-{item["score"][1]}" data-hint=""', html)

    def test_rejects_impossible_scores_and_duplicate_options(self):
        for change, error in [
            (lambda items: items.reverse(), '六项运动'),
            (lambda items: items[0].update(margin=1), '得分或分差'),
            (lambda items: items[1].update(margin=12), '分差超过得分'),
            (lambda items: items[2].update(subject='Eva'), '交代双方'),
            (lambda items: items[3].update(points=-1), '得分或分差'),
            (lambda items: items[4].update(reverse=1), '顺序或讲解'),
            (lambda items: items[5]['wrong'][0].update(score=[45, 40]), '比分选项重复'),
            (lambda items: items[5]['wrong'][0].update(score=[35]), '错项需提供双方得分'),
            (lambda items: items[5]['wrong'][1].pop('hint'), '两组比分'),
        ]:
            data = json.loads(win_reports.DATA_PATH.read_text(encoding='utf-8'))
            change(data['items'])
            with self.subTest(error=error), self.assertRaisesMessage(ImproperlyConfigured, error):
                win_reports._prepare(data, self.photos)
