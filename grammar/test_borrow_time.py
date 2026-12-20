import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase

from . import borrow_time


class BorrowTimeTests(SimpleTestCase):
    def setUp(self):
        self.photos = {name: {'id': name, 'src': f'{name}.jpg'} for name in borrow_time.ITEMS}

    def test_monday_is_day_zero_and_by_includes_the_deadline(self):
        timeline = borrow_time.prepare_time(self.photos)
        scenes = timeline['scenes']
        self.assertEqual([s['initial']['answer'] for s in scenes], ['early', 'due', 'late'])
        for scene, due in zip(scenes, (4, 2, 3)):
            self.assertEqual(scene['photo']['id'], scene['id'])
            self.assertEqual(scene['deadline']['en'], f'Please return it by {borrow_time.DAYS[due - 1][0]}.')
            self.assertEqual([day['n'] for day in scene['days'] if day['due']], [due])
            self.assertEqual(scene['days'][0]['kept']['en'], 'I kept it for one day.')
            self.assertEqual(scene['days'][0]['returned']['en'], 'I returned it on Tuesday.')
            self.assertEqual(scene['days'][-1]['kept']['en'], 'I kept it for six days.')
            self.assertEqual(scene['days'][-1]['returned']['en'], 'I returned it on Sunday.')
            for day in scene['days']:
                self.assertEqual(day['answer'], 'early' if day['n'] < due else 'due' if day['n'] == due else 'late')
                self.assertIn(day['day'], day['result'])
                self.assertIn(f"相隔 {day['n']} 天", day['result'])

    def test_each_record_has_a_readable_answer_without_scripts(self):
        timeline = borrow_time.prepare_time(self.photos)
        html = render_to_string('english_borrow/_time.html', {'timeline': timeline})
        self.assertIn('id="timeline"', html)
        self.assertIn('data-sp-say="Can I borrow this book for a week?"', html)
        for scene in timeline['scenes']:
            initial = scene['initial']
            self.assertIn(f'id="timeline-{scene["id"]}"', html)
            self.assertIn(f'data-time-length="{initial["n"]}">', html)
            self.assertIn(f'data-result="{initial["result"]}">', html)
            self.assertIn(f'data-time-result tabindex="-1">{initial["result"]}</p>', html)
            for line in [scene['borrowed'], scene['deadline'], initial['kept'], initial['returned']]:
                self.assertIn(f'data-sp-say="{line["en"]}"', html)

    def test_reject_missing_or_inconsistent_time_data(self):
        for change, error in [
            (lambda d: d['scenes'].reverse(), '书、相机和自行车'),
            (lambda d: d['scenes'][0].update(duration=True), '六天内'),
            (lambda d: d['scenes'][1].update(duration=0), '六天内'),
            (lambda d: d['scenes'][1].update(due=7), '六天内'),
            (lambda d: d['scenes'][2].update(due=4), '提前、到期当天和逾期'),
            (lambda d: d['scenes'][0]['borrowed'].update(after=' a book on Tuesday.'), '周一'),
            (lambda d: d['request'].update(word='lend'), '商量借期'),
        ]:
            data = json.loads(borrow_time.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(error=error), self.assertRaisesMessage(ImproperlyConfigured, error):
                borrow_time._prepare(data, self.photos)
        with self.assertRaisesMessage(ImproperlyConfigured, '没有对应照片'):
            borrow_time.prepare_time({})
