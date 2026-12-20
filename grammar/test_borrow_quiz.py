import json
from collections import Counter
from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import borrow, borrow_quiz

PHOTOS = {key: {'id': key, 'src': f'english_borrow/photos/{key}.jpg', 'alt': '实景照片'}
          for key in 'book desk shelf drop ruler pencil umbrella bike camera run'.split()}


class BorrowQuizTests(SimpleTestCase):
    def test_questions_cover_roles_time_forms_and_review_targets(self):
        quiz = borrow_quiz.prepare_quiz(PHOTOS)
        self.assertEqual([len(group['questions']) for group in quiz['groups']], [12, 6, 6])
        questions = quiz['questions']
        self.assertEqual(Counter(q['family'] for q in questions), dict.fromkeys(borrow.WORDS, 6))
        self.assertEqual({borrow.VERB.search(q['sentence']).group().lower() for q in questions}, set(borrow.FAMILY))
        self.assertEqual({q['photo'] for q in questions if q['image']}, set(PHOTOS))
        self.assertEqual({q['target'] for q in questions},
                         {f'pair-{key}' for key in borrow.PAIRS} | {f'word-{key}' for key in borrow.WORDS})
        for q in questions:
            self.assertEqual([c['word'] for c in q['choices'] if not c['hint']], [q['answer']])
            self.assertEqual(len({c['hint'] for c in q['choices']}), 3)
        by_id = {q['id']: q for q in questions}
        self.assertEqual(by_id['ruler']['target'], 'pair-request')
        self.assertIn('borrowing a camera', by_id['camera']['sentence'])
        self.assertIn('for the weekend', by_id['camera']['sentence'])
        self.assertEqual(by_id['camera']['target'], 'word-borrow')
        self.assertEqual(by_id['race']['target'], 'word-keep')

    def test_template_uses_only_correct_sentences_for_audio(self):
        quiz = borrow_quiz.prepare_quiz(PHOTOS)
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
        source = json.loads(borrow_quiz.DATA_PATH.read_text(encoding='utf-8'))
        for kind, change, error in [
            ('fill', {'hints': {'keep': '留用', 'lend': '借出'}}, 'borrow 和 keep'),
            ('fill', {'hints': {'lend': '提示', 'borrows': '提示'}}, '两条不同的错项提示'),
            ('fill', {'target': 'pair-back'}, '回看内容与动词不符'),
            ('fix', {'photo': 'missing'}, '找不到照片'),
            ('fix', {'wrong': 'missing'}, '画线处应对应一个错项'),
            ('listen', {'answer': 'lend'}, '三种中文意思'),
            ('listen', {'sentence': 'Can I borrow it and return it tomorrow?'}, '只含一个目标动词'),
        ]:
            with self.subTest(change=change):
                data = deepcopy(source)
                data[kind][0].update(change)
                with self.assertRaisesMessage(ImproperlyConfigured, error):
                    borrow_quiz.validate_quiz(data, PHOTOS)
