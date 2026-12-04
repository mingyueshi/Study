from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase
from django.urls import reverse

from .angle_course import course, prepare_problem
from .angle_figures import construct, geometry, measure, pieces_model


class AngleCourseTests(SimpleTestCase):
    def test_constructions_match_separate_angle_chases(self):
        for kind, values, expected in [
            ('triangle', [78, 22], {'ACB': 80}),
            ('extended', [65, 46], {'CBD': 134, 'ACB': 69}),
            ('split', [38, 68, 112], {'ACD': 30, 'DCB': 44, 'CDB': 68}),
            ('cross', [30, 80, 50], {'CDX': 100, 'ABX': 70, 'AXB': 30, 'CXD': 30}),
            ('parallelogram', [30, 40], {'AXD': 70, 'AXB': 110}),
            ('pentagon', [145, 145], {'BCD': 70, 'DEA': 90}),
        ]:
            points, _ = construct({'kind': kind, 'angles': values})
            for name, degrees in expected.items():
                with self.subTest(kind=kind, name=name):
                    self.assertAlmostEqual(measure(points, name), degrees)

    def test_sum_model_for_all_three_triangle_types(self):
        for a, b in [(50, 60), (35, 55), (108, 32)]:
            parts = pieces_model(a, b)['parts']
            self.assertEqual([p['value'] for p in parts], [a, b, 180 - a - b])
            for p in parts:
                self.assertAlmostEqual(p['x'] + p['dx'], 240)
                self.assertAlmostEqual(p['y'] + p['dy'], 243)

    def test_rejects_bad_diagram_or_intermediate_explanation(self):
        with self.assertRaises(ImproperlyConfigured):
            construct({'kind': 'split', 'angles': [30, 70, 50]})
        with self.assertRaises(ImproperlyConfigured):
            geometry({'kind': 'triangle', 'angles': [30, 70], 'equal': ['AC', 'BC']})
        example = deepcopy(next(l for l in course() if l['id'] == 'split')['examples'][0])
        example['steps'][0]['equation'] = '180° − 60° = 120°'
        with self.assertRaises(ImproperlyConfigured):
            prepare_problem(example)

    def test_lesson_and_practice_entries(self):
        home = self.client.get(reverse('triangle-angles'))
        for lesson in course():
            url = reverse('triangle-angles-lesson', args=[lesson['id']])
            self.assertContains(home, url)
            page = self.client.get(url)
            self.assertContains(page, '亲子动手做')
            self.assertContains(page, ' data-walk', count=len(lesson['examples']))
            exercise_url = reverse('triangle-angles-practice', args=[lesson['id']])
            self.assertContains(page, exercise_url)
            practice = self.client.get(exercise_url)
            self.assertContains(practice, 'data-question data-correct=', count=len(lesson['exercises']))
            for item in lesson['examples']:
                self.assertContains(page, f'id="{item["id"]}"')
        mixed = self.client.get(reverse('triangle-angles-mixed'))
        self.assertCountEqual([q['lesson_id'] for q in mixed.context['items']], [l['id'] for l in course()])
        self.assertEqual(
            self.client.get(reverse('triangle-angles-lesson', args=['missing-topic'])).status_code, 404
        )
