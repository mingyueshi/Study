import json
from collections import Counter
from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import bring, bring_quiz

PHOTOS = {key: {'id': key, 'src': f'english_bring/photos/{key}.jpg', 'alt': '实景照片'}
          for key in 'classroom library books kitchen party cake schoolbag dog water boxes snow parcel'.split()}


class BringQuizTests(SimpleTestCase):
    def test_practice_covers_every_verb_and_photo(self):
        quiz = bring_quiz.prepare_quiz(PHOTOS)
        self.assertEqual([len(group['questions']) for group in quiz['groups']], [12, 6, 6])
        for group in quiz['groups']:
            self.assertEqual({q['family'] for q in group['questions']}, set(bring.WORDS))
        self.assertEqual(Counter(q['family'] for q in quiz['questions']), dict.fromkeys(bring.WORDS, 6))
        self.assertCountEqual([q['photo'] for q in quiz['questions'] if q['image']], PHOTOS)
        for q in quiz['questions']:
            self.assertEqual([c['word'] for c in q['choices'] if not c['hint']], [q['answer']])
            self.assertEqual(len({c['hint'] for c in q['choices']}), 3)
        by_id = {q['id']: q for q in quiz['questions']}
        self.assertEqual(by_id['here']['target'], 'pair-direction')
        self.assertEqual(by_id['schoolbag']['target'], 'word-carry')
        self.assertEqual(by_id['party']['target'], 'pair-meeting')
        self.assertEqual(by_id['snow']['sentence'], "Liu Fei takes the snow to the children's home.")

    def test_shared_quiz_template_reads_only_corrected_sentences(self):
        quiz = bring_quiz.prepare_quiz(PHOTOS)
        html = render_to_string('english_speaking/_quiz.html', {'quiz': quiz})
        self.assertEqual(html.count('data-sp-question='), 24)
        self.assertEqual(html.count('data-sp-option='), 72)
        self.assertEqual(html.count('data-sp-transcript'), 6)
        self.assertEqual(html.count('data-sp-say='), 30)
        for q in quiz['questions']:
            self.assertIn(f'href="#{q["target"]}" data-sp-review', html)
            self.assertEqual(html.count(f'data-sp-say="{escape(q["sentence"])}"'), 2 if q['kind'] == 'listen' else 1)
            if q['kind'] == 'fix':
                wrong = q['wrong'].join(q['blank'])
                self.assertNotIn(f'data-sp-say="{escape(wrong)}"', html)
        fallback = html.split('<noscript>')[1]
        self.assertEqual(fallback.count('核对答案'), 24)
        self.assertEqual(fallback.count('<u>'), 6)
        self.assertIn('刘飞把雪带到了儿童之家。', fallback)

    def test_rejects_ambiguous_or_unusable_questions(self):
        source = json.loads(bring_quiz.DATA_PATH.read_text(encoding='utf-8'))
        for kind, i, change, error in [
            ('fill', 0, {'hints': {'fetch': '提示', 'brings': '再想想'}}, 'bring 和 fetch'),
            ('fill', 1, {'hints': {'carry': '提示', 'taking': '再想想'}}, 'take 和 carry'),
            ('fill', 0, {'hints': {'take': '提示', 'brings': '提示'}}, '两条不同的错项提示'),
            ('fix', 0, {'photo': 'missing'}, '找不到照片'),
            ('fix', 0, {'wrong': 'fetching'}, '画线处应对应一个错项'),
            ('listen', 0, {'target': 'pair-hands'}, '回看内容与动词不符'),
            ('listen', 0, {'answer': 'bring'}, '三种中文意思'),
        ]:
            with self.subTest(change=change):
                data = deepcopy(source)
                data[kind][i].update(change)
                with self.assertRaisesMessage(ImproperlyConfigured, error):
                    bring_quiz.validate_quiz(data, PHOTOS)
