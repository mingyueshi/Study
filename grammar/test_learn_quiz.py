import json
from collections import Counter
from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import learn, learn_quiz

PHOTOS = {key: {'id': key, 'src': f'english_learn/photos/{key}.jpg', 'alt': '实景照片', 'caption': '主课提问'}
          for key in 'piano swim bike guitar teacher books map writing basketball chess classroom bird'.split()}


class LearnQuizTests(SimpleTestCase):
    def test_four_forms_per_verb_and_all_review_targets(self):
        quiz = learn_quiz.prepare_quiz(PHOTOS)
        self.assertEqual([len(group['questions']) for group in quiz['groups']], [12, 6, 6])
        questions = quiz['questions']
        self.assertEqual(Counter(q['family'] for q in questions), dict.fromkeys(learn.WORDS, 6))
        self.assertEqual({q['answer'] for q in questions if q['kind'] != 'listen'}, set(learn.FAMILY))
        self.assertCountEqual([q['photo'] for q in questions if q['image']], PHOTOS.keys())
        self.assertEqual({q['target'] for q in questions},
                         {f'pair-{key}' for key in learn.PAIRS} | {f'word-{key}' for key in learn.WORDS})
        for q in questions:
            self.assertEqual([c['word'] for c in q['choices'] if not c['hint']], [q['answer']])
            self.assertEqual(len({c['hint'] for c in q['choices']}), 3)
            if q['kind'] != 'listen':
                self.assertEqual(learn.VERB.search(q['sentence']).group(), q['answer'])
            if q['image']:
                self.assertEqual(q['image']['caption'], q['image']['alt'])
                self.assertEqual(PHOTOS[q['photo']]['caption'], '主课提问')

    def test_correct_audio_underline_and_answers_without_scripts(self):
        quiz = learn_quiz.prepare_quiz(PHOTOS)
        html = render_to_string('english_speaking/_quiz.html', {'quiz': quiz})
        self.assertEqual(html.count('data-sp-question='), 24)
        self.assertEqual(html.count('data-sp-option='), 72)
        self.assertEqual(html.count('data-sp-transcript'), 6)
        self.assertEqual(html.count('data-sp-say='), 30)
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

    def test_rejects_ambiguous_choices_spelling_traps_and_broken_references(self):
        source = json.loads(learn_quiz.DATA_PATH.read_text(encoding='utf-8'))
        for kind, change, error in [
            ('fill', {'hints': {'learn': '学', 'study': '学科'}}, 'learn 和 study'),
            ('fill', {'hints': {'taught': '过去式', 'teaches': '三单'}}, '至少要比较两种动词'),
            ('fill', {'hints': {'practise': '英式拼法', 'practice': '美式拼法'}}, '应使用学过的词形'),
            ('fill', {'target': 'pair-skill'}, '回看内容与动词不符'),
            ('fix', {'photo': 'missing'}, '找不到照片'),
            ('fix', {'wrong': 'learn'}, '画线处应对应一个错项'),
            ('listen', {'answer': 'practiced'}, '三种中文意思'),
            ('listen', {'sentence': 'I practiced while you studied.'}, '只含一个目标动词'),
        ]:
            with self.subTest(kind=kind, change=change):
                data = deepcopy(source)
                data[kind][0].update(change)
                with self.assertRaisesMessage(ImproperlyConfigured, error):
                    learn_quiz.validate_quiz(data, PHOTOS)
