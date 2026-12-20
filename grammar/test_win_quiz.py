import json
from collections import Counter
from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import win_quiz, winning

PHOTOS = {key: {'id': key, 'src': f'english_win/photos/{key}.jpg', 'alt': '实景照片', 'caption': '主课提问'}
          for key in 'soccer basketball tennis chess race swim medal trophy dance pingpong volleyball hockey scoreboard'.split()}


class WinQuizTests(SimpleTestCase):
    def test_verb_forms_photos_and_review_targets(self):
        quiz = win_quiz.prepare_quiz(PHOTOS)
        self.assertEqual([len(group['questions']) for group in quiz['groups']], [12, 6, 6])
        questions = quiz['questions']
        self.assertEqual(Counter(q['family'] for q in questions), dict.fromkeys(winning.WORDS, 6))
        answers = {q['id']: q['answer'] for q in questions if q['kind'] != 'listen'}
        self.assertEqual(set(answers.values()), set(winning.FAMILY))
        self.assertEqual(answers['faster'], 'beat')  # Can I ...?
        self.assertEqual(answers['pingpong'], 'beat')  # last Saturday
        self.assertCountEqual([q['photo'] for q in questions if q['image']], PHOTOS.keys() - {'scoreboard'})
        self.assertEqual({q['target'] for q in questions},
                         {f'pair-{key}' for key in winning.PAIRS} | {f'word-{key}' for key in winning.WORDS})
        for q in questions:
            self.assertEqual([c['word'] for c in q['choices'] if not c['hint']], [q['answer']])
            self.assertEqual(len({c['hint'] for c in q['choices']}), 3)
            if q['image']:
                self.assertEqual(q['image']['caption'], q['image']['alt'])
                self.assertEqual(PHOTOS[q['photo']]['caption'], '主课提问')

    def test_only_correct_sentences_spoken_and_no_script_fallback(self):
        quiz = win_quiz.prepare_quiz(PHOTOS)
        html = render_to_string('english_speaking/_quiz.html', {'quiz': quiz})
        self.assertEqual(html.count('data-sp-question='), 24)
        self.assertEqual(html.count('data-sp-option='), 72)
        self.assertEqual(html.count('data-sp-transcript'), 6)
        fallback = html.split('<noscript>')[1]
        self.assertEqual(fallback.count('核对答案'), 24)
        for q in quiz['questions']:
            self.assertIn(f'href="#{q["target"]}" data-sp-review', html)
            self.assertIn(escape(q['sentence']), fallback)
            self.assertEqual(html.count(f'data-sp-say="{escape(q["sentence"])}"'), 2 if q['kind'] == 'listen' else 1)
            if q['kind'] == 'fix':
                wrong = q['wrong'].join(q['blank'])
                self.assertNotIn(f'data-sp-say="{escape(wrong)}"', html)
                self.assertIn(f'<u>{escape(q["wrong"])}</u>', fallback)

    def test_rejects_incomplete_forms_or_inconsistent_references(self):
        source = json.loads(win_quiz.DATA_PATH.read_text(encoding='utf-8'))
        for kind, change, error in [
            ('fill', {'answer': 'wins'}, '全部词形'),
            ('fill', {'hints': {'winning': '进行中', 'wins': '三单'}}, '至少要比较两种动词'),
            ('fill', {'hints': {'winned': '过去式', 'beat': '原形'}}, '应使用学过的词形'),
            ('fill', {'target': 'pair-sides'}, '回看内容与动词不符'),
            ('fix', {'photo': 'missing'}, '找不到照片'),
            ('fix', {'wrong': 'lost'}, '画线处应对应一个错项'),
            ('listen', {'answer': 'tied'}, '三种中文意思'),
            ('listen', {'sentence': 'They tied and we lost.'}, '只含一个目标动词'),
        ]:
            with self.subTest(kind=kind, change=change):
                data = deepcopy(source)
                data[kind][0].update(change)
                with self.assertRaisesMessage(ImproperlyConfigured, error):
                    win_quiz.validate_quiz(data, PHOTOS)
