import json
from collections import Counter
from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import senses, senses_quiz

PHOTOS = {key: {'id': key, 'src': f'english_senses/photos/{key}.jpg', 'alt': '实景照片', 'caption': '词卡提问'}
          for key in 'apple bread cloud bell rose soup scarf lemon piano stone snow ice-cream'.split()}


class SensesQuizTests(SimpleTestCase):
    def test_forms_photos_and_review_targets(self):
        quiz = senses_quiz.prepare_quiz(PHOTOS)
        self.assertEqual([len(group['questions']) for group in quiz['groups']], [15, 8, 7])
        questions = quiz['questions']
        self.assertEqual(Counter(q['family'] for q in questions), dict.fromkeys(senses.WORDS, 6))
        self.assertEqual({senses.VERB.search(q['sentence']).group().lower() for q in questions}, set(senses.FAMILY))
        self.assertEqual({q['photo'] for q in questions if q['image']}, set(PHOTOS))
        self.assertEqual({q['target'] for q in questions},
                         {f'pair-{key}' for key in senses.PAIRS} | {f'word-{key}' for key in senses.WORDS})
        for q in questions:
            self.assertEqual([c['word'] for c in q['choices'] if not c['hint']], [q['answer']])
            self.assertEqual(len({c['hint'] for c in q['choices']}), 3)
            if q['kind'] != 'listen':
                self.assertEqual(senses.VERB.search(q['sentence']).group(), q['answer'])
            if q['image']:
                self.assertEqual(q['image']['caption'], q['image']['alt'])
                self.assertEqual(PHOTOS[q['photo']]['caption'], '词卡提问')
        by_id = {q['id']: q for q in questions}
        self.assertEqual(by_id['window']['target'], 'pair-evidence')
        self.assertEqual(by_id['cloud']['target'], 'word-look')
        self.assertEqual(by_id['piano']['target'], 'pair-voice')

    def test_template_reading_and_fallback(self):
        quiz = senses_quiz.prepare_quiz(PHOTOS)
        html = render_to_string('english_speaking/_quiz.html', {'quiz': quiz})
        self.assertEqual(html.count('data-sp-question='), 30)
        self.assertEqual(html.count('data-sp-option='), 90)
        self.assertEqual(html.count('data-sp-transcript'), 7)
        self.assertEqual(html.count('data-sp-say='), 37)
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

    def test_rejects_one_verb_only_and_inconsistent_references(self):
        source = json.loads(senses_quiz.DATA_PATH.read_text(encoding='utf-8'))
        for kind, change, error in [
            ('fill', {'hints': {'looks': '单数', 'looked': '过去式'}}, '至少要比较两种感官动词'),
            ('fill', {'hints': {'see': '看见', 'taste': '尝'}}, '选项应使用学过的词形'),
            ('fill', {'hints': {'smell': '再想想', 'feel': '再想想'}}, '两条不同的错项提示'),
            ('fill', {'target': 'pair-sample'}, '回看内容与动词不符'),
            ('fix', {'photo': 'missing'}, '找不到照片'),
            ('fix', {'wrong': 'missing'}, '画线处应对应一个错项'),
            ('listen', {'answer': 'sounds'}, '三种中文意思'),
            ('listen', {'sentence': 'You look tired and sound sleepy.'}, '只含一个目标动词'),
        ]:
            with self.subTest(change=change):
                data = deepcopy(source)
                data[kind][0].update(change)
                with self.assertRaisesMessage(ImproperlyConfigured, error):
                    senses_quiz.validate_quiz(data, PHOTOS)
