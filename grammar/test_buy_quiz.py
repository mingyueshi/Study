import json
from collections import Counter
from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import buy_quiz, buying

PHOTOS = {key: {'id': key, 'src': f'english_buy/photos/{key}.jpg', 'alt': '实景照片', 'caption': '主课提问'}
          for key in ('notebook pencil apple market pay wallet strawberries bread books shoes bike cake '
                      'bag clock piano').split()}


class BuyQuizTests(SimpleTestCase):
    def test_verb_forms_photos_and_review_targets(self):
        quiz = buy_quiz.prepare_quiz(PHOTOS)
        self.assertEqual([len(group['questions']) for group in quiz['groups']], [15, 8, 7])
        questions = quiz['questions']
        self.assertEqual(Counter(q['family'] for q in questions), dict.fromkeys(buying.WORDS, 6))
        self.assertEqual({q['answer'] for q in questions if q['kind'] != 'listen'}, set(buying.FAMILY))
        self.assertCountEqual([q['photo'] for q in questions if q['image']], PHOTOS.keys())
        self.assertEqual({q['target'] for q in questions},
                         {f'pair-{key}' for key in buying.PAIRS} | {f'word-{key}' for key in buying.WORDS})
        for q in questions:
            self.assertEqual([c['word'] for c in q['choices'] if not c['hint']], [q['answer']])
            self.assertEqual(len({c['hint'] for c in q['choices']}), 3)
            if q['image']:
                self.assertEqual(q['image']['caption'], q['image']['alt'])
                self.assertEqual(PHOTOS[q['photo']]['caption'], '主课提问')

    def test_present_past_and_ongoing_cost(self):
        questions = {q['id']: q for q in buy_quiz.prepare_quiz(PHOTOS)['questions']}
        self.assertEqual(questions['day-ticket']['sentence'], 'How much does a day ticket cost?')
        self.assertEqual(questions['two-tickets']['sentence'], 'The two tickets cost us forty yuan last Saturday.')
        self.assertIn('is costing me', questions['rental']['sentence'])
        self.assertIn('costs five yuan', questions['cup-of-tea']['sentence'])

    def test_one_cost_does_not_cover_two_forms(self):
        data = json.loads(buy_quiz.DATA_PATH.read_text(encoding='utf-8'))
        for item in data['fill']:
            if item['id'] in ('day-ticket', 'two-tickets'):
                item.update(answer='costs', hints={'cost': '原形', 'pays': '付钱'})
        with self.assertRaisesMessage(ImproperlyConfigured, 'cost 至少出现两次'):
            buy_quiz.validate_quiz(data, PHOTOS)

    def test_only_correct_sentences_spoken_and_no_script_fallback(self):
        quiz = buy_quiz.prepare_quiz(PHOTOS)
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
        source = json.loads(buy_quiz.DATA_PATH.read_text(encoding='utf-8'))
        for kind, change, error in [
            ('fill', {'answer': 'buys'}, '全部词形'),
            ('fill', {'hints': {'buying': '进行中', 'buys': '三单'}}, '至少要比较两种购物动词'),
            ('fill', {'hints': {'costed': '估算成本', 'sell': '卖出'}}, '应使用学过的词形'),
            ('fill', {'target': 'pair-price'}, '回看内容与动词不符'),
            ('fix', {'photo': 'missing'}, '找不到照片'),
            ('fix', {'photo': 'clock'}, '使用不同的照片'),
            ('fix', {'wrong': 'spends'}, '画线处应对应一个错项'),
            ('listen', {'answer': 'paid'}, '三种中文意思'),
            ('listen', {'sentence': 'I paid for the bag I bought.'}, '只含一个目标动词'),
        ]:
            with self.subTest(kind=kind, change=change):
                data = deepcopy(source)
                data[kind][0].update(change)
                with self.assertRaisesMessage(ImproperlyConfigured, error):
                    buy_quiz.validate_quiz(data, PHOTOS)
