import json
from collections import Counter
from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import cook_quiz, cooking

PHOTOS = {key: {'id': key, 'src': f'english_cook/photos/{key}.jpg', 'alt': '实景照片', 'caption': '主课提问'}
          for key in 'cook pot steamer pan oven eggs fried buns bread potatoes baked water soup dumplings cake'.split()}


class CookQuizTests(SimpleTestCase):
    def test_forms_photos_and_review_targets(self):
        quiz = cook_quiz.prepare_quiz(PHOTOS)
        self.assertEqual([len(group['questions']) for group in quiz['groups']], [15, 8, 7])
        questions = quiz['questions']
        self.assertEqual(Counter(q['family'] for q in questions), dict.fromkeys(cooking.WORDS, 6))
        self.assertEqual({q['answer'] for q in questions if q['kind'] != 'listen'}, set(cooking.FAMILY))
        self.assertCountEqual([q['photo'] for q in questions if q['image']], PHOTOS.keys())
        self.assertEqual({q['target'] for q in questions},
                         {f'pair-{key}' for key in cooking.PAIRS} | {f'word-{key}' for key in cooking.WORDS})
        for q in questions:
            self.assertEqual([c['word'] for c in q['choices'] if not c['hint']], [q['answer']])
            self.assertEqual(len({c['hint'] for c in q['choices']}), 3)
            if q['image']:
                self.assertEqual(q['image']['caption'], q['image']['alt'])
                self.assertEqual(PHOTOS[q['photo']]['caption'], '主课提问')

    def test_only_correct_sentences_spoken_and_no_script_fallback(self):
        quiz = cook_quiz.prepare_quiz(PHOTOS)
        html = render_to_string('english_speaking/_quiz.html', {'quiz': quiz})
        self.assertEqual(html.count('data-sp-question='), 30)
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

    def test_cook_and_specific_method_must_not_both_fit(self):
        for method, forms in cooking.FORMS.items():
            if method == 'cook':
                continue
            for general, specific in zip(cooking.FORMS['cook'], forms):
                with self.subTest(word=specific), self.assertRaisesMessage(ImproperlyConfigured, '同类词形'):
                    cook_quiz._check_options('food', [general, specific, 'cooks' if general == 'cook' else 'cook'])

    def test_rejects_incomplete_forms_invalid_questions_and_broken_links(self):
        source = json.loads(cook_quiz.DATA_PATH.read_text(encoding='utf-8'))
        for kind, change, error in [
            ('fill', {'answer': 'boils'}, '全部词形'),
            ('fill', {'hints': {'boiling': '进行中', 'boils': '三单'}}, '至少要比较两种动词'),
            ('fill', {'hints': {'fryed': '过去式', 'steam': '原形'}}, '应使用学过的词形'),
            ('fill', {'hints': {'cook': '烹饪', 'steam': '隔水蒸'}}, '同类词形'),
            ('fill', {'target': 'pair-job'}, '回看内容与动词不符'),
            ('fix', {'photo': 'missing'}, '找不到照片'),
            ('fix', {'wrong': 'fries'}, '画线处应对应一个错项'),
            ('listen', {'answer': 'cook'}, '三种中文意思'),
            ('listen', {'sentence': 'The cook baked a cake.'}, '只含一个目标动词'),
        ]:
            with self.subTest(kind=kind, change=change):
                data = deepcopy(source)
                data[kind][0].update(change)
                with self.assertRaisesMessage(ImproperlyConfigured, error):
                    cook_quiz.validate_quiz(data, PHOTOS)
