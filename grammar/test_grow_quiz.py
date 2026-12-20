import json
from collections import Counter
from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import grow_quiz, growing

PHOTOS = {key: {'id': key, 'src': f'english_grow/photos/{key}.jpg', 'alt': '实景照片', 'caption': '主课提问'}
          for key in 'seedling vine basket apples rice wheat strawberries sunflower corn potatoes tree clothes'.split()}


class GrowQuizTests(SimpleTestCase):
    def test_verb_forms_photos_and_review_targets(self):
        quiz = grow_quiz.prepare_quiz(PHOTOS)
        self.assertEqual([len(group['questions']) for group in quiz['groups']], [12, 6, 6])
        questions = quiz['questions']
        self.assertEqual(Counter(q['family'] for q in questions), dict.fromkeys(growing.WORDS, 6))
        self.assertEqual({q['answer'] for q in questions if q['kind'] != 'listen'}, set(growing.FAMILY))
        self.assertCountEqual([q['photo'] for q in questions if q['image']], PHOTOS.keys())
        self.assertEqual({q['target'] for q in questions},
                         {f'pair-{key}' for key in growing.PAIRS} | {f'word-{key}' for key in growing.WORDS})
        for q in questions:
            self.assertEqual([c['word'] for c in q['choices'] if not c['hint']], [q['answer']])
            self.assertEqual(len({c['hint'] for c in q['choices']}), 3)
            if q['image']:
                self.assertEqual(q['image']['caption'], q['image']['alt'])
                self.assertEqual(PHOTOS[q['photo']]['caption'], '主课提问')

    def test_only_correct_sentences_spoken_and_no_script_fallback(self):
        quiz = grow_quiz.prepare_quiz(PHOTOS)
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

    def test_rejects_overlapping_choices_incomplete_forms_and_broken_links(self):
        source = json.loads(grow_quiz.DATA_PATH.read_text(encoding='utf-8'))
        for kind, change, error in [
            ('fill', {'hints': {'grow': '生长', 'planted': '过去式'}}, 'plant 和 grow 的同类词形'),
            ('fix', {'answer': 'picked', 'hints': {'harvested': '收获', 'plant': '原形'}}, 'pick 和 harvest 的同类词形'),
            ('fill', {'answer': 'plants'}, '全部词形'),
            ('fill', {'hints': {'planting': '进行中', 'plants': '三单'}}, '至少要比较两种动词'),
            ('fill', {'hints': {'growed': '过去式', 'pick': '原形'}}, '应使用学过的词形'),
            ('fill', {'target': 'pair-choice'}, '回看内容与动词不符'),
            ('fix', {'photo': 'missing'}, '找不到照片'),
            ('fix', {'wrong': 'grows'}, '画线处应对应一个错项'),
            ('listen', {'answer': 'picked'}, '三种中文意思'),
            ('listen', {'sentence': 'They picked a plant.'}, '只含一个目标动词'),
        ]:
            with self.subTest(kind=kind, change=change):
                data = deepcopy(source)
                data[kind][0].update(change)
                with self.assertRaisesMessage(ImproperlyConfigured, error):
                    grow_quiz.validate_quiz(data, PHOTOS)
