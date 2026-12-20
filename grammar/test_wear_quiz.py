import json
from collections import Counter
from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import wear, wear_quiz

PHOTOS = {key: {'id': key, 'src': f'english_wear/photos/{key}.jpg', 'alt': '实景照片', 'caption': '词卡提问'}
          for key in 'coat hat scarf gloves boots shoes glasses helmet uniform blue-dress'.split()}


class WearQuizTests(SimpleTestCase):
    def test_questions_cover_actions_forms_and_review_targets(self):
        quiz = wear_quiz.prepare_quiz(PHOTOS)
        self.assertEqual([len(group['questions']) for group in quiz['groups']], [12, 6, 6])
        questions = quiz['questions']
        self.assertEqual(Counter(q['family'] for q in questions), dict.fromkeys(wear.WORDS, 6))
        self.assertEqual({wear.VERB.search(q['sentence']).group().lower() for q in questions}, set(wear.FAMILY))
        self.assertEqual({q['photo'] for q in questions if q['image']}, set(PHOTOS))
        self.assertEqual({q['target'] for q in questions},
                         {f'pair-{key}' for key in wear.PAIRS} | {f'word-{key}' for key in wear.WORDS})
        for q in questions:
            self.assertEqual([c['word'] for c in q['choices'] if not c['hint']], [q['answer']])
            self.assertEqual(len({c['hint'] for c in q['choices']}), 3)
            if q['kind'] != 'listen':
                self.assertEqual(wear.VERB.search(q['sentence']).group(), q['answer'])
            if q['image']:
                self.assertEqual(q['image']['caption'], q['image']['alt'])
                self.assertEqual(PHOTOS[q['photo']]['caption'], '词卡提问')
        by_id = {q['id']: q for q in questions}
        self.assertEqual(by_id['coat']['target'], 'pair-action')
        self.assertEqual(by_id['gloves']['target'], 'word-take-off')
        self.assertEqual(by_id['glasses']['target'], 'pair-accessory')

    def test_template_uses_only_correct_sentences_for_audio(self):
        quiz = wear_quiz.prepare_quiz(PHOTOS)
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

    def test_rejects_ambiguous_options_and_broken_references(self):
        source = json.loads(wear_quiz.DATA_PATH.read_text(encoding='utf-8'))
        for kind, change, error in [
            ('fill', {'hints': {'wear': '穿着', 'take off': '脱下'}}, 'put on 和 wear'),
            ('fill', {'hints': {'take-off': '脱下', 'dress': '穿衣'}}, '选项应使用学过的词形'),
            ('fill', {'hints': {'take off': '提示', 'puts on': '提示'}}, '两条不同的错项提示'),
            ('fill', {'target': 'pair-ready'}, '回看内容与动词不符'),
            ('fix', {'photo': 'missing'}, '找不到照片'),
            ('fix', {'wrong': 'missing'}, '画线处应对应一个错项'),
            ('listen', {'answer': 'put on'}, '三种中文意思'),
            ('listen', {'sentence': 'Please put on your coat and take off your hat.'}, '只含一个目标动词'),
        ]:
            with self.subTest(change=change):
                data = deepcopy(source)
                data[kind][0].update(change)
                with self.assertRaisesMessage(ImproperlyConfigured, error):
                    wear_quiz.validate_quiz(data, PHOTOS)
