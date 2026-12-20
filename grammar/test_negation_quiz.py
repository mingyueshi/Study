import json
from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import negation, negation_quiz

PHOTOS = {key: {'src': f'english_negation/photos/{key}.jpg', 'alt': '情境照片'}
          for key in 'empty milk parking swimming fish school bag park wallet basketball hot apples'.split()}


class NegationQuizTests(SimpleTestCase):
    def setUp(self):
        self.base = json.loads(negation.DATA_PATH.read_text(encoding='utf-8'))['quiz']
        self.base['questions'] = [negation._question(q, i) for i, q in enumerate(self.base['questions'], 1)]

    def test_preserves_originals_and_checks_all_four_families_each_round(self):
        self.base['questions'].reverse()
        quiz = negation_quiz.prepare_quiz(self.base, PHOTOS)
        self.assertEqual([len(group['questions']) for group in quiz['groups']], [12, 6, 6])
        for old, new in zip(self.base['questions'], quiz['questions']):
            self.assertEqual({key: new[key] for key in old}, old)
        for group in quiz['groups']:
            self.assertEqual({q['family'] for q in group['questions']}, set(negation.WORDS))
        for q in quiz['questions']:
            self.assertEqual(len(q['choices']), 3)
            self.assertEqual([c['word'] for c in q['choices'] if not c['hint']], [q['answer']])
            if q['kind'] == 'fix':
                self.assertIn(q['wrong'], q['hints'])
                self.assertEqual(q['sentence'], q['en'].replace('___', q['answer']))
        questions = {q['id']: q for q in quiz['questions']}
        self.assertEqual(questions['park']['target'], 'word-didnt')
        self.assertEqual(questions['apples']['target'], 'pair-person')
        self.assertEqual(questions['pool']['sentence'], "Don't swim here!")

    def test_read_aloud_only_uses_correct_english_and_answers_work_without_script(self):
        quiz = negation_quiz.prepare_quiz(self.base, PHOTOS)
        html = render_to_string('english_negation/_quiz.html', {'quiz': quiz})
        self.assertEqual(html.count('data-neg-question='), 24)
        self.assertEqual(html.count('data-neg-option='), 72)
        self.assertEqual(html.count('data-neg-transcript'), 6)
        self.assertEqual(html.count('data-neg-say='), 30)
        for q in quiz['questions']:
            self.assertIn(f'href="#{q["target"]}" data-neg-review', html)
            self.assertEqual(html.count(f'data-neg-say="{escape(q["sentence"])}"'), 2 if q['kind'] == 'listen' else 1)
        fallback = html.split('<noscript>')[1]
        self.assertEqual(fallback.count('核对答案'), 24)
        self.assertEqual(fallback.count('<u>'), 6)
        self.assertIn('这里禁止停车。', fallback)
        self.assertIn(escape("She doesn't like apples."), fallback)

    def test_rejects_ambiguous_choices_bad_answers_missing_images_and_unrelated_reviews(self):
        source = json.loads(negation_quiz.DATA_PATH.read_text(encoding='utf-8'))
        for section, key, change, error in [
            ('fill', 'fish', {'hints': {'not': '提示', "don't": '另一个提示'}}, '互不重复'),
            ('fill', 'fish', {'hints': {'not': '提示', 'No': '另一个提示'}}, '提示与原题选项不符'),
            ('fill', 'fish', {'hints': {'not': '提示', 'no': '提示'}}, '两条不同的错项提示'),
            ('fix', 0, {'id': 'park'}, 'ID 缺失或重复'),
            ('fix', 0, {'wrong': 'likes'}, '错处应有对应的提示'),
            ('fix', 0, {'en': 'She ___ ___ apples.'}, '只标出一处'),
            ('fix', 0, {'photo': 'missing'}, '找不到照片'),
            ('fix', 0, {'answer': "doesn't like no"}, '含一个否定词'),
            ('listen', 0, {'answer': 'yes'}, '使用相应语言'),
            ('listen', 0, {'target': 'pair-no-any'}, '回看内容与考点不符'),
            ('listen', 2, {'sentence': "He doesn't take his bag."}, '覆盖四类否定词'),
        ]:
            with self.subTest(change=change):
                broken = deepcopy(source)
                broken[section][key].update(change)
                with self.assertRaisesMessage(ImproperlyConfigured, error):
                    negation_quiz.validate_quiz(self.base, PHOTOS, broken)
