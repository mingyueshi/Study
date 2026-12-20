import json

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import make_tasks


class MakeTasksTests(SimpleTestCase):
    def setUp(self):
        self.photos = {key: {'id': key, 'src': f'{key}.jpg', 'alt': '实景说明', 'caption': '原图注'}
                       for key in make_tasks.TASKS}

    def test_do_and_make_are_both_available_for_the_same_puzzle(self):
        tasks = make_tasks.prepare_tasks(self.photos)
        self.assertEqual(tasks['total'], 7)
        self.assertEqual({scene['id']: [row['word'] for row in scene['rows']] for scene in tasks['scenes']}, {
            'homework': ['do'], 'bed': ['make'], 'dishes': ['do'], 'cake': ['make'],
            'puzzle': ['do', 'make'], 'ship': ['make'],
        })
        for scene in tasks['scenes']:
            self.assertEqual(scene['photo']['id'], scene['id'])
            self.assertEqual(scene['photo']['caption'], scene['photo']['alt'])
            self.assertEqual(self.photos[scene['id']]['caption'], '原图注')
        solve, design = next(scene['rows'] for scene in tasks['scenes'] if scene['id'] == 'puzzle')
        self.assertIn('do this puzzle', solve['en'])
        self.assertIn('make a puzzle', design['en'])
        for field in ('clue', 'hint', 'why', 'zh'):
            self.assertNotEqual(solve[field], design[field])

    def test_all_examples_readable_without_scripts_and_only_correct_answers_have_audio(self):
        tasks = make_tasks.prepare_tasks(self.photos)
        html = render_to_string('english_make/_tasks.html', {'tasks': tasks})
        self.assertIn('id="tasks"', html)
        self.assertEqual(html.count('data-task-answer '), 7)
        self.assertEqual(html.count('data-task-pick='), 14)
        self.assertEqual(html.count('data-sp-say='), 7)
        for scene in tasks['scenes']:
            self.assertIn(f'id="tasks-{scene["id"]}"', html)
            self.assertIn(f'href="#credit-{scene["id"]}"', html)
            for row in scene['rows']:
                self.assertIn(f'data-sp-say="{escape(row["en"])}"', html)
                self.assertIn(escape(row['why']), html)
                self.assertIn(escape(row['clue']), html)
                self.assertIn(f'data-task-hint="{escape(row["hint"])}"', html)

    def test_rejects_wrong_verbs_missing_explanations_and_mismatched_images(self):
        for change, error in [
            (lambda d: d.pop('intro'), '活动说明'),
            (lambda d: d['scenes'].pop(), '六张不同的照片'),
            (lambda d: d['scenes'][0].pop('label'), '缺少实景名称'),
            (lambda d: d['scenes'][0]['rows'][0].update(word='make'), '搭配与情境不符'),
            (lambda d: d['scenes'][1]['rows'][0].pop('hint'), '误选提示'),
            (lambda d: d['scenes'][2]['rows'][0].update(after=' the homework.'), '含有图中物品'),
            (lambda d: d['scenes'][3]['rows'][0].pop('why'), '答后讲解'),
            (lambda d: d['scenes'][4]['rows'].pop(), '搭配与情境不符'),
            (lambda d: d['scenes'][5]['rows'][0].update(before='I can do and '), '高亮唯一'),
        ]:
            data = json.loads(make_tasks.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(error=error), self.assertRaisesMessage(ImproperlyConfigured, error):
                make_tasks._prepare(data, self.photos)
        self.photos.pop('cake')
        with self.assertRaisesMessage(ImproperlyConfigured, '没有对应照片'):
            make_tasks.prepare_tasks(self.photos)
