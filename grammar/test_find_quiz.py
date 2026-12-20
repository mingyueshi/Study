import json
from collections import Counter
from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import find_quiz, finding

PHOTOS = {key: {'id': key, 'src': f'english_find/photos/{key}.jpg', 'alt': '实景照片', 'caption': '主课提问'}
          for key in 'cat bird frog bag keys drawer glasses field ball blue-dress timetable library'.split()}


class FindQuizTests(SimpleTestCase):
    def test_forms_photos_and_review_targets(self):
        quiz = find_quiz.prepare_quiz(PHOTOS)
        self.assertEqual([len(group['questions']) for group in quiz['groups']], [12, 6, 6])
        questions = quiz['questions']
        self.assertEqual(Counter(q['family'] for q in questions), dict.fromkeys(finding.WORDS, 6))
        self.assertEqual({finding.VERB.search(q['sentence']).group().lower() for q in questions}, set(finding.FAMILY))
        self.assertCountEqual([q['photo'] for q in questions if q['image']], PHOTOS.keys())
        self.assertEqual({q['target'] for q in questions},
                         {f'pair-{key}' for key in finding.PAIRS} | {f'word-{key}' for key in finding.WORDS})
        for q in questions:
            self.assertEqual([c['word'] for c in q['choices'] if not c['hint']], [q['answer']])
            self.assertEqual(len({c['hint'] for c in q['choices']}), 3)
            if q['kind'] != 'listen':
                self.assertEqual(finding.VERB.search(q['sentence']).group(), q['answer'])
            if q['image']:
                self.assertEqual(q['image']['caption'], q['image']['alt'])
                self.assertEqual(PHOTOS[q['photo']]['caption'], '主课提问')
        by_id = {q['id']: q for q in questions}
        self.assertEqual(by_id['wallet']['target'], 'pair-result')
        self.assertEqual(by_id['drawer']['target'], 'word-search')
        self.assertEqual(by_id['timetable']['target'], 'pair-answer')
        self.assertEqual(by_id['timetable']['family'], 'find-out')

    def test_template_reads_only_correct_sentences_and_keeps_answers_without_scripts(self):
        quiz = find_quiz.prepare_quiz(PHOTOS)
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

    def test_rejects_ambiguous_choices_partial_phrases_and_broken_references(self):
        source = json.loads(find_quiz.DATA_PATH.read_text(encoding='utf-8'))
        for kind, change, error in [
            ('fill', {'hints': {'searching': '搜寻', 'looked for': '过去式'}}, 'look-for 和 search'),
            ('fill', {'hints': {'find': '结果', 'find out': '信息'}}, 'find 和 find-out'),
            ('fill', {'hints': {'look-for': '格式', 'find': '结果'}}, '选项应使用学过的词形'),
            ('fill', {'target': 'pair-place'}, '回看内容与动词不符'),
            ('fix', {'photo': 'missing'}, '找不到照片'),
            ('fix', {'wrong': 'missing'}, '画线处应对应一个错项'),
            ('listen', {'answer': 'found out'}, '三种中文意思'),
            ('listen', {'sentence': 'I looked for a key and found it.'}, '只含一个目标动词'),
        ]:
            with self.subTest(change=change):
                data = deepcopy(source)
                data[kind][0].update(change)
                with self.assertRaisesMessage(ImproperlyConfigured, error):
                    find_quiz.validate_quiz(data, PHOTOS)
        row = next(q for q in source['fill'] if q['answer'] == 'find out')
        row.update(en='Can you ___ out who called?', answer='find', hints={'look for': '找', 'finds': '三单'})
        with self.assertRaisesMessage(ImproperlyConfigured, '空位应覆盖整个目标动词'):
            find_quiz.validate_quiz(source, PHOTOS)
