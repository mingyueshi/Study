import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase

from . import melt_reports


class MeltReportsTests(SimpleTestCase):
    def setUp(self):
        self.photos = {key: {'id': key, 'src': f'{key}.jpg', 'caption': '原图注'} for key in melt_reports.SCENES}

    def test_each_time_cue_selects_a_single_complete_verb_phrase(self):
        scenes = melt_reports.prepare_reports(self.photos)['scenes']
        self.assertEqual([s['id'] for s in scenes], ['icecream', 'lake', 'sugar', 'glass'])
        expected = {
            'icecream': ('melts', 'is melting', 'melted'),
            'lake': ('freezes', 'is freezing', 'froze'),
            'sugar': ('dissolves', 'is dissolving', 'dissolved'),
            'glass': ('condenses', 'is condensing', 'condensed'),
        }
        cues = {
            'usual': ('usually', 'every winter', 'often'),
            'now': ('right now', 'as we speak'),
            'past': ('yesterday', 'last night', 'a minute ago'),
        }
        for scene in scenes:
            key = scene['id']
            self.assertEqual(scene['photo']['caption'], scene['caption'])
            self.assertEqual(self.photos[key]['caption'], '原图注')
            answers = dict(zip(cues, expected[key]))
            self.assertCountEqual([q['id'] for q in scene['questions']], list(cues))
            for q in scene['questions']:
                self.assertEqual(q['family'], melt_reports.SCENES[key])
                self.assertEqual(q['en'], q['before'] + q['word'] + q['after'])
                self.assertEqual(q['word'], answers[q['id']])
                self.assertTrue(any(cue in q['en'] and cue in q['hint'] for cue in cues[q['id']]))
                self.assertCountEqual([(c['id'], c['text']) for c in q['choices']], answers.items())
                self.assertEqual(len({c['hint'] for c in q['choices']}), 3)
        self.assertIn('The lake froze over last night.', [q['en'] for q in scenes[1]['questions']])

    def test_all_answers_and_photo_credits_are_visible_without_scripts(self):
        reports = melt_reports.prepare_reports(self.photos)
        html = render_to_string('english_melt/_reports.html', {'reports': reports})
        self.assertIn('data-report-controls hidden', html)
        self.assertEqual(html.count('data-report-game hidden'), 12)
        self.assertEqual(html.count('<div data-report-answer>'), 12)
        self.assertEqual(html.count('data-sp-say='), 12)
        self.assertEqual(html.count('data-report-pick='), 36)
        for scene in reports['scenes']:
            self.assertIn(f'id="reports-{scene["id"]}"', html)
            self.assertIn(f'href="#credit-{scene["id"]}"', html)
            self.assertIn(scene['tip'], html)
            for q in scene['questions']:
                self.assertIn(f'data-sp-say="{q["en"]}"', html)
                self.assertIn(f'<strong>{q["word"]}</strong>', html)
                self.assertIn(q['zh'], html)
                self.assertIn(q['hint'], html)

    def test_reject_incomplete_or_inconsistent_reports(self):
        for change, error in [
            (lambda d: d.pop('tip'), '说明和小结'),
            (lambda d: d['hints'].pop('now'), '错题提示'),
            (lambda d: d['scenes'][2].update(id='glass'), '四组实景'),
            (lambda d: d['scenes'][1].pop('caption'), '图注'),
            (lambda d: d['scenes'][0]['lines'].pop(), '各练一次'),
            (lambda d: d['scenes'][0]['lines'][0].update(id='now'), '各练一次'),
            (lambda d: d['scenes'][0]['lines'][0].pop('zh'), '句子、任务或线索'),
            (lambda d: d['scenes'][0]['lines'][0].update(hint='再想想'), '题干中的线索'),
            (lambda d: d['scenes'][0]['lines'][0].update(before='Ice cream'), '题干中的线索'),
            (lambda d: d['scenes'][0]['lines'][1].update(before='My ice cream is'), '完整的谓语'),
            (lambda d: d['scenes'][0]['lines'][0].update(before='Ice cream melts usually'), '唯一的目标动词'),
        ]:
            data = json.loads(melt_reports.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(error=error), self.assertRaisesMessage(ImproperlyConfigured, error):
                melt_reports._prepare(data, self.photos)
        with self.assertRaisesMessage(ImproperlyConfigured, '没有对应照片'):
            melt_reports.prepare_reports({})
