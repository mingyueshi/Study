from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase
from django.urls import reverse

from .arithmetic import checked_steps, lessons, validate_lessons, value


class ArithmeticTests(SimpleTestCase):
    def test_rejects_wrong_intermediate_step_even_with_correct_final_answer(self):
        with self.assertRaises(ImproperlyConfigured):
            checked_steps({'steps': ['641 − 399', '641 − 400 − 1', '242']})
        self.assertEqual(value('0.1 + 0.2'), value('0.3'))

    def test_checks_series_endpoints_and_sign_across_the_gap(self):
        self.assertEqual(value('40 − 38 + 36 − 34 + … + 4 − 2'), 20)
        self.assertEqual(value('18 − 16 + 14 − 12 + … − 4 + 2'), 10)
        for invalid in ('2 + 4 + 6 + … + 97 + 100', '40 − 38 + 36 − … + 3 − 2',
                        '2 + 4 + 6 − … + 98 + 100'):
            with self.subTest(invalid=invalid), self.assertRaises(ImproperlyConfigured):
                value(invalid)

    def test_rejects_wrong_blank_and_ambiguous_choices(self):
        for field, replacement in [('blank', '2 + □ = 4'), ('choices', ['372', '370 + 2'])]:
            data = deepcopy(lessons())
            question = next(q for lesson in data for method in lesson['methods']
                            for q in method['exercises'] if field in q)
            question[field] = replacement
            with self.subTest(field=field), self.assertRaises(ImproperlyConfigured):
                validate_lessons(data)

    def test_visual_frames_reject_bad_labels_and_unequal_math(self):
        for replacement in ([4, '452'], [True, '452'], [1, '453']):
            data = deepcopy(lessons())
            data[0]['methods'][0]['visual']['frames'][0]['parts'][0] = replacement
            with self.subTest(replacement=replacement), self.assertRaises(ImproperlyConfigured):
                validate_lessons(data)

    def test_directory_and_each_lesson_practice_share_content(self):
        directory = self.client.get(reverse('arithmetic'))
        self.assertContains(directory, '沿过道分开看')
        for lesson in lessons():
            url = reverse('arithmetic-lesson', args=[lesson['id']])
            exercise_url = reverse('arithmetic-practice', args=[lesson['id']])
            self.assertContains(directory, url)
            page = self.client.get(url)
            self.assertContains(page, exercise_url)
            self.assertContains(page, 'class="ac-worked ac-demo"', count=len(lesson['methods']))
            for method in lesson['methods']:
                for frame, line in zip(method['frames'], method['steps'], strict=True):
                    self.assertEqual(''.join(piece['text'] for piece in frame['pieces']), line)
                    self.assertContains(page, frame['caption'])
            practice = self.client.get(exercise_url)
            self.assertContains(practice, 'data-question data-correct=',
                                count=sum(len(m['exercises']) for m in lesson['methods']))
            for method in lesson['methods']:
                self.assertContains(page, f'id="{method["id"]}"')
                self.assertContains(practice, f'{url}#{method["id"]}')

    def test_mixed_practice_draws_one_question_per_lesson(self):
        page = self.client.get(reverse('arithmetic-mixed'))
        self.assertCountEqual([item['lesson']['id'] for item in page.context['items']],
                              [lesson['id'] for lesson in lessons()])
        self.assertContains(page, '再抽一组')
        self.assertNotIn('sessionid', page.cookies)
        self.assertEqual(self.client.get(reverse('arithmetic-lesson', args=['unknown'])).status_code, 404)
