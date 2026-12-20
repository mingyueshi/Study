import json
from collections import Counter
from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import rise_quiz, rising

PHOTOS = {key: {'id': key, 'src': f'english_rise/photos/{key}.jpg', 'alt': '实景照片', 'caption': '主课提问'}
          for key in 'sunrise flag hand leaf basket ball balloon rain river snow thermometer price curtain kite plane'.split()}


class RiseQuizTests(SimpleTestCase):
    def test_forms_photos_and_both_sides_of_every_comparison(self):
        quiz = rise_quiz.prepare_quiz(PHOTOS)
        self.assertEqual([len(group['questions']) for group in quiz['groups']], [15, 8, 7])
        questions = quiz['questions']
        self.assertEqual(Counter(q['family'] for q in questions), dict.fromkeys(rising.FORMS, 6))
        self.assertEqual({q['answer'] for q in questions if q['kind'] != 'listen'}, set(rising.FAMILY))
        self.assertCountEqual([q['photo'] for q in questions if q['image']], PHOTOS.keys())
        targets = {(f'word-{key}', key) for key in rising.FORMS}
        targets.update((f'pair-{key}', word) for key, words in rising.PAIRS.items() for word in words)
        self.assertEqual({(q['target'], q['family']) for q in questions}, targets)
        for q in questions:
            self.assertEqual([c['word'] for c in q['choices'] if not c['hint']], [q['answer']])
            self.assertEqual(len({c['hint'] for c in q['choices']}), 3)
            if q['image']:
                self.assertEqual(q['image']['caption'], q['image']['alt'])
                self.assertEqual(PHOTOS[q['photo']]['caption'], '主课提问')

    def test_subjects_and_changes(self):
        rows = {q['id']: q for q in rise_quiz.prepare_quiz(PHOTOS)['questions']}
        self.assertIn('the flag rise', rows['watch-flag']['sentence'])
        self.assertIn('raise the flag', rows['school-team']['sentence'])
        self.assertIn('by two degrees', rows['cooler']['sentence'])
        self.assertIn('to six dollars', rows['sale']['sentence'])
        # 这几处的 fall、lower 或 drop 都可表示下降，不能让两个自然的说法互相判错。
        for key, alternative in [('cooler', 'dropped'), ('river', 'falling'), ('sale', 'dropped'),
                                 ('cheaper', 'falls'), ('drain', 'drops')]:
            self.assertNotIn(alternative, rows[key]['hints'])

    def test_only_correct_sentences_spoken_and_no_script_fallback(self):
        quiz = rise_quiz.prepare_quiz(PHOTOS)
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
        source = json.loads(rise_quiz.DATA_PATH.read_text(encoding='utf-8'))
        for kind, change, error in [
            ('fill', {'answer': 'rose'}, '全部词形'),
            ('fill', {'hints': {'rising': '进行中', 'rises': '三单'}}, '至少要比较两种动作'),
            ('fill', {'hints': {'rised': '拼写', 'raise': '举起'}}, '应使用学过的词形'),
            ('fill', {'target': 'pair-hand'}, '回看内容与动词不符'),
            ('fix', {'photo': 'missing'}, '找不到照片'),
            ('fix', {'photo': 'leaf'}, '使用不同的照片'),
            ('fix', {'wrong': 'drops'}, '画线处应对应一个错项'),
            ('listen', {'answer': 'rose'}, '三种中文意思'),
            ('listen', {'sentence': 'I dropped a ball and it fell.'}, '只含一个目标动词'),
        ]:
            with self.subTest(kind=kind, change=change):
                data = deepcopy(source)
                data[kind][0].update(change)
                with self.assertRaisesMessage(ImproperlyConfigured, error):
                    rise_quiz.validate_quiz(data, PHOTOS)
