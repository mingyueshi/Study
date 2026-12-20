import json
from collections import Counter
from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import speaking, speaking_quiz

PHOTOS = {key: {'id': key, 'src': f'english_speaking/photos/{key}.jpg', 'alt': '实景照片'}
          for key in 'race coach stage team wave story class friends phone cheer gate library'.split()}


class SpeakingQuizTests(SimpleTestCase):
    def test_each_mode_covers_four_verbs_with_distinct_feedback(self):
        quiz = speaking_quiz.prepare_quiz(PHOTOS)
        self.assertEqual([len(group['questions']) for group in quiz['groups']], [12, 6, 6])
        for group in quiz['groups']:
            self.assertEqual({q['family'] for q in group['questions']}, set(speaking.WORDS))
        self.assertEqual(Counter(q['family'] for q in quiz['questions']), dict.fromkeys(speaking.WORDS, 6))
        self.assertEqual({q['photo'] for q in quiz['questions'] if q['image']}, set(PHOTOS))
        for q in quiz['questions']:
            self.assertEqual(len(q['choices']), 3)
            self.assertEqual([c['word'] for c in q['choices'] if not c['hint']], [q['answer']])
            self.assertEqual(len({c['hint'] for c in q['choices']}), 3)
            if q['kind'] != 'listen':
                self.assertEqual(q['sentence'], q['answer'].join(q['blank']))
            if q['kind'] == 'fix':
                self.assertIn(q['wrong'], q['hints'])
        by_id = {q['id']: q for q in quiz['questions']}
        self.assertEqual(by_id['hello']['target'], 'pair-message')
        self.assertEqual(by_id['wave']['target'], 'word-say')
        self.assertEqual(by_id['coach']['sentence'], 'The coach told us to warm up yesterday.')
        self.assertEqual(by_id['friends']['target'], 'pair-language')

    def test_uses_correct_english_for_audio_and_works_without_javascript(self):
        quiz = speaking_quiz.prepare_quiz(PHOTOS)
        html = render_to_string('english_speaking/_quiz.html', {'quiz': quiz})
        self.assertEqual(html.count('data-sp-question='), 24)
        self.assertEqual(html.count('data-sp-option='), 72)
        self.assertEqual(html.count('data-sp-transcript'), 6)
        self.assertEqual(html.count('data-sp-say='), 30)
        for q in quiz['questions']:
            self.assertIn(f'href="#{q["target"]}" data-sp-review', html)
            self.assertEqual(html.count(f'data-sp-say="{escape(q["sentence"])}"'), 2 if q['kind'] == 'listen' else 1)
        fallback = html.split('<noscript>')[1]
        self.assertEqual(fallback.count('核对答案'), 24)
        self.assertEqual(fallback.count('<u>'), 6)
        self.assertIn('莉莉让我在门口等。', fallback)
        self.assertIn('Lina can <u>speaks</u> two languages.', fallback)
        self.assertIn('Lina can speak two languages.', fallback)

    def test_rejects_ambiguous_options_unrelated_reviews_and_bad_questions(self):
        source = json.loads(speaking_quiz.DATA_PATH.read_text(encoding='utf-8'))
        for kind, i, change, error in [
            ('fill', 0, {'hints': {'say': '提示', 'tell': '另一个提示'}}, '三个不同的选项'),
            ('fill', 0, {'hints': {'tell': '提示', 'says': '提示'}}, '两条不同的错项提示'),
            ('fill', 0, {'answer': 'invent'}, '学过的词形'),
            ('fill', 0, {'wrong': 'tell'}, '只有改错题能指定错词'),
            ('fill', 2, {'hints': {'speak': '提示', 'told': '另一个提示'}}, '同时给出 talk 和 speak'),
            ('fix', 0, {'id': 'hello'}, 'ID 缺失或重复'),
            ('fix', 1, {'wrong': 'speak'}, '画线处应对应一个错项'),
            ('fix', 1, {'en': 'Lina ___ ___ two languages.'}, '一个独立的空位'),
            ('fix', 1, {'photo': 'missing'}, '找不到照片'),
            ('listen', 0, {'sentence': 'I want to say, "Please talk."'}, '只含一个目标动词'),
            ('listen', 0, {'answer': 'yes'}, '三种中文意思'),
            ('listen', 0, {'target': 'pair-chat'}, '回看内容与动词不符'),
            ('listen', 0, {'sentence': 'We all said, "Thank you, Coach!"'}, '出现重复例句'),
        ]:
            with self.subTest(change=change):
                broken = deepcopy(source)
                broken[kind][i].update(change)
                with self.assertRaisesMessage(ImproperlyConfigured, error):
                    speaking_quiz.validate_quiz(broken, PHOTOS)
