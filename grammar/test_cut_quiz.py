import json
from collections import Counter
from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import cut_quiz, cutting

PHOTOS = {
    key: {'id': key, 'src': f'english_cut/photos/{key}.jpg', 'alt': '实景照片', 'caption': '主课提问'}
    for key in 'half cucumber bread carrot cubes banana peel herbs onion apple lemon cake pizza salad scissors'.split()
}


class CutQuizTests(SimpleTestCase):
    def test_forms_photos_and_both_sides_of_every_comparison(self):
        quiz = cut_quiz.prepare_quiz(PHOTOS)
        self.assertEqual([len(group['questions']) for group in quiz['groups']], [15, 8, 7])
        questions = quiz['questions']
        self.assertEqual(Counter(q['family'] for q in questions), dict.fromkeys(cutting.FORMS, 6))
        fill = Counter(q['family'] for q in questions if q['kind'] == 'fill')
        self.assertEqual(fill, dict.fromkeys(cutting.FORMS, 3))
        self.assertEqual({q['answer'] for q in questions if q['kind'] != 'listen'}, set(cutting.FAMILY))
        self.assertCountEqual([q['photo'] for q in questions if q['image']], PHOTOS.keys())
        targets = {(f'word-{key}', key) for key in cutting.FORMS}
        targets.update((f'pair-{key}', word) for key, words in cutting.PAIRS.items() for word in words)
        self.assertEqual({(q['target'], q['family']) for q in questions}, targets)
        for q in questions:
            self.assertEqual([c['word'] for c in q['choices'] if not c['hint']], [q['answer']])
            self.assertEqual(len({c['hint'] for c in q['choices']}), 3)
            if q['image']:
                self.assertEqual(q['image']['caption'], q['image']['alt'])
                self.assertEqual(PHOTOS[q['photo']]['caption'], '主课提问')

    def test_results_and_verb_forms(self):
        rows = {q['id']: q for q in cut_quiz.prepare_quiz(PHOTOS)['questions']}
        self.assertIn('cut the sandwich in half', rows['lunch']['sentence'])
        self.assertIn('cut the ribbon', rows['ribbon']['sentence'])
        self.assertIn('cutting', rows['paper']['sentence'])
        self.assertIn('slicing', rows['cool-rounds']['sentence'])
        self.assertIn('chopping', rows['onion']['sentence'])
        self.assertIn('dicing', rows['cubes']['sentence'])
        self.assertIn('peeling', rows['snack']['sentence'])
        self.assertNotEqual(cutting.FAMILY[rows['cool-rounds']['wrong']], rows['cool-rounds']['family'])
        self.assertEqual(cutting.FAMILY[rows['herbs']['wrong']], rows['herbs']['family'])

    def test_cut_and_a_specific_method_cannot_compete_in_the_same_form(self):
        for action in ('slice', 'chop', 'dice'):
            for general, specific in zip(cutting.FORMS['cut'], cutting.FORMS[action]):
                with self.subTest(options=(general, specific)), self.assertRaisesMessage(
                        ImproperlyConfigured, '同类词形分开出题'):
                    cut_quiz._check_options('item', [general, specific, 'peel'])

    def test_only_correct_sentences_spoken_and_no_script_fallback(self):
        quiz = cut_quiz.prepare_quiz(PHOTOS)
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

    def test_rejects_incomplete_forms_invalid_questions_and_broken_links(self):
        source = json.loads(cut_quiz.DATA_PATH.read_text(encoding='utf-8'))
        for kind, change, error in [
            ('fix', {'answer': 'slice'}, '全部词形'),
            ('fill', {'hints': {'cutting': '进行中', 'cuts': '三单'}}, '至少要比较两种动作'),
            ('fill', {'hints': {'cutted': '拼写', 'peel': '去皮'}}, '应使用学过的词形'),
            ('fill', {'hints': {'sliced': '切片', 'peel': '去皮'}}, '同类词形分开出题'),
            ('fill', {'target': 'pair-shape'}, '回看内容与动词不符'),
            ('fix', {'photo': 'missing'}, '找不到照片'),
            ('fix', {'photo': 'banana'}, '使用不同的照片'),
            ('fix', {'wrong': 'cuts'}, '画线处应对应一个错项'),
            ('listen', {'answer': 'cut'}, '三种中文意思'),
            ('listen', {'sentence': 'I peeled and sliced the apple.'}, '只含一个目标动词'),
        ]:
            with self.subTest(kind=kind, change=change):
                data = deepcopy(source)
                data[kind][0].update(change)
                with self.assertRaisesMessage(ImproperlyConfigured, error):
                    cut_quiz.validate_quiz(data, PHOTOS)
