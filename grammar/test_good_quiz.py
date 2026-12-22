import json
from collections import Counter
from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import good, good_quiz
from .good_photos import prepare_photos


class GoodQuizTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.photos = prepare_photos()

    def test_distribution_photos_and_reviews(self):
        quiz = good_quiz.prepare_quiz(self.photos)
        self.assertEqual([len(group['questions']) for group in quiz['groups']], [15, 8, 7])
        rows = quiz['questions']
        self.assertEqual(Counter(q['family'] for q in rows), dict.fromkeys(good.WORDS, 6))
        self.assertEqual(Counter(q['answer'] for q in rows if q['kind'] == 'fill'), dict.fromkeys(good.WORDS, 3))
        self.assertCountEqual([q['photo'] for q in rows if q['image']], self.photos.keys())
        reviews = {(f'word-{word}', word) for word in good.WORDS}
        reviews.update((f'pair-{key}', word) for key, pair in good.PAIRS.items() for word in pair)
        self.assertEqual({(q['target'], q['family']) for q in rows}, reviews)
        for q in rows:
            self.assertEqual([c['word'] for c in q['choices'] if not c['hint']], [q['answer']])
            self.assertEqual(len({c['hint'] for c in q['choices']}), 3)
            if q['image']:
                self.assertEqual(q['image']['caption'], self.photos[q['photo']]['alt'])
                self.assertNotEqual(q['image']['caption'], self.photos[q['photo']]['caption'])

    def test_position_meaning_and_tone(self):
        rows = {q['id']: q for q in good_quiz.prepare_quiz(self.photos)['questions']}
        self.assertIn('a good swimmer', rows['swimmer']['sentence'])
        self.assertIn('plays the guitar very well', rows['guitar']['sentence'])
        self.assertIn('smells nice', rows['soup']['sentence'])
        self.assertIn('fine lines', rows['thin-lines']['sentence'])
        self.assertIn('great joy', rows['joy']['sentence'])
        self.assertIn('fine with me', rows['time']['sentence'])
        self.assertIn('sounds great', rows['school-picnic']['sentence'])
        self.assertIn('feel good about', rows['medal']['sentence'])
        self.assertIn('feel well', rows['concert']['sentence'])

    def test_no_script_answers_and_only_correct_sentences_spoken(self):
        quiz = good_quiz.prepare_quiz(self.photos)
        html = render_to_string('english_speaking/_quiz.html', {'quiz': quiz})
        self.assertEqual(html.count('data-sp-option='), 90)
        self.assertEqual(html.count('data-sp-transcript'), 7)
        fallback = html.split('<noscript>')[1]
        self.assertEqual(fallback.count('核对答案'), 30)
        for q in quiz['questions']:
            self.assertIn(f'href="#{q["target"]}" data-sp-review', html)
            self.assertIn(escape(q['sentence']), fallback)
            self.assertEqual(html.count(f'data-sp-say="{escape(q["sentence"])}"'), 2 if q['kind'] == 'listen' else 1)
            if q['kind'] == 'fix':
                wrong = q['wrong'].join(q['blank'])
                self.assertNotIn(f'data-sp-say="{escape(wrong)}"', html)
                self.assertIn(f'<u>{escape(q["wrong"])}</u>', fallback)

    def test_rejects_misplaced_answer_and_unusable_questions(self):
        source = json.loads(good_quiz.DATA_PATH.read_text(encoding='utf-8'))
        for kind, change, error in [
            ('fill', {'answer': 'Good'}, '大小写'),
            ('fill', {'en': 'The good pianist plays ___.', 'answer': 'nicely'}, '目标词放在空位'),
            ('fill', {'hints': {'goodly': '数量多', 'well': '看搭配'}}, '应使用学过的词形'),
            ('fill', {'target': 'pair-plan'}, '回看内容'),
            ('fix', {'photo': 'missing'}, '找不到照片'),
            ('fix', {'photo': source['listen'][0]['photo']}, '使用不同的照片'),
            ('fix', {'wrong': 'good'}, '画线处应对应一个错项'),
            ('listen', {'answer': 'nice'}, '三种中文意思'),
            ('listen', {'sentence': 'I feel good and I sing well.'}, '只含一个目标'),
        ]:
            with self.subTest(kind=kind, change=change):
                data = deepcopy(source)
                data[kind][0].update(change)
                with self.assertRaisesMessage(ImproperlyConfigured, error):
                    good_quiz.validate_quiz(data, self.photos)
