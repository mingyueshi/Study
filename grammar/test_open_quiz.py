import json
from collections import Counter
from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import open_quiz, opening

PHOTOS = {key: {'id': key, 'src': f'english_open/photos/{key}.jpg', 'alt': '实景照片', 'caption': '主课提问'}
          for key in 'door window lock lamp tv laptop shop lights fan radio book bag bike gate drawer'.split()}


class OpenQuizTests(SimpleTestCase):
    def test_verb_forms_photos_and_review_targets(self):
        quiz = open_quiz.prepare_quiz(PHOTOS)
        self.assertEqual([len(group['questions']) for group in quiz['groups']], [15, 8, 7])
        questions = quiz['questions']
        self.assertEqual(Counter(q['family'] for q in questions), dict.fromkeys(opening.FORMS, 6))
        self.assertEqual({q['answer'] for q in questions if q['kind'] != 'listen'}, set(opening.FAMILY))
        self.assertCountEqual([q['photo'] for q in questions if q['image']], PHOTOS.keys())
        self.assertEqual({q['target'] for q in questions},
                         {f'pair-{key}' for key in opening.PAIRS} | {f'word-{key}' for key in opening.FORMS})
        for q in questions:
            self.assertEqual([c['word'] for c in q['choices'] if not c['hint']], [q['answer']])
            self.assertEqual(len({c['hint'] for c in q['choices']}), 3)
            if q['image']:
                self.assertEqual(q['image']['caption'], q['image']['alt'])
                self.assertEqual(PHOTOS[q['photo']]['caption'], '主课提问')

    def test_door_and_laptop_require_different_actions(self):
        rows = {q['id']: q for q in open_quiz.prepare_quiz(PHOTOS)['questions']}
        self.assertEqual(rows['quiet']['sentence'], 'Please close the door quietly.')
        self.assertEqual(rows['key']['sentence'], 'Did you lock the door?')
        self.assertEqual(rows['lid']['sentence'], 'I opened my laptop to clean the screen.')
        self.assertEqual(rows['start']['sentence'], 'I turned on my laptop and signed in.')
        for pair, ids in [('key', ('quiet', 'key')), ('laptop', ('lid', 'start'))]:
            self.assertEqual({rows[key]['target'] for key in ids}, {f'pair-{pair}'})

    def test_only_correct_sentences_spoken_and_no_script_fallback(self):
        quiz = open_quiz.prepare_quiz(PHOTOS)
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
        source = json.loads(open_quiz.DATA_PATH.read_text(encoding='utf-8'))
        for kind, change, error in [
            ('fix', {'answer': 'turns on'}, '全部词形'),
            ('fill', {'hints': {'opening': '进行中', 'opens': '三单'}}, '至少要比较两种动作'),
            ('fill', {'hints': {'turn-on': '连字符', 'turn off': '关掉电器'}}, '应使用学过的词形'),
            ('fill', {'target': 'pair-power'}, '回看内容与动词不符'),
            ('fix', {'photo': 'missing'}, '找不到照片'),
            ('fix', {'photo': 'tv'}, '使用不同的照片'),
            ('fix', {'wrong': 'locks'}, '画线处应对应一个错项'),
            ('listen', {'answer': 'turned off'}, '三种中文意思'),
            ('listen', {'sentence': 'I closed the door and locked it.'}, '只含一个目标动词'),
            ('listen', {'sentence': 'Please turn off them.'}, '代词应放在'),
        ]:
            with self.subTest(kind=kind, change=change):
                data = deepcopy(source)
                data[kind][0].update(change)
                with self.assertRaisesMessage(ImproperlyConfigured, error):
                    open_quiz.validate_quiz(data, PHOTOS)
