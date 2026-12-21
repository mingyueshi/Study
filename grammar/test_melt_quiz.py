import json
from collections import Counter
from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.html import escape

from . import melt_quiz, melting

PHOTOS = {
    key: {'id': key, 'src': f'english_melt/photos/{key}.jpg', 'alt': '实景照片', 'caption': '主课提问'}
    for key in 'ice salt icecream snow lake glass window laundry puddle pond sugar chocolate dew cloud water'.split()
}


class MeltQuizTests(SimpleTestCase):
    def test_forms_photos_and_both_sides_of_every_comparison(self):
        quiz = melt_quiz.prepare_quiz(PHOTOS)
        self.assertEqual([len(group['questions']) for group in quiz['groups']], [15, 8, 7])
        questions = quiz['questions']
        self.assertEqual(Counter(q['family'] for q in questions), dict.fromkeys(melting.FORMS, 6))
        fill = Counter(q['family'] for q in questions if q['kind'] == 'fill')
        self.assertEqual(fill, dict.fromkeys(melting.FORMS, 3))
        self.assertEqual({q['answer'] for q in questions if q['kind'] != 'listen'}, set(melting.FAMILY))
        self.assertCountEqual([q['photo'] for q in questions if q['image']], PHOTOS.keys())
        targets = {(f'word-{key}', key) for key in melting.FORMS}
        targets.update((f'pair-{key}', word) for key, words in melting.PAIRS.items() for word in words)
        self.assertEqual({(q['target'], q['family']) for q in questions}, targets)
        for q in questions:
            self.assertEqual([c['word'] for c in q['choices'] if not c['hint']], [q['answer']])
            self.assertEqual(len({c['hint'] for c in q['choices']}), 3)
            if q['image']:
                self.assertEqual(q['image']['caption'], q['image']['alt'])
                self.assertEqual(PHOTOS[q['photo']]['caption'], '主课提问')

    def test_changes_of_state_and_dissolving(self):
        rows = {q['id']: q for q in melt_quiz.prepare_quiz(PHOTOS)['questions']}
        self.assertIn('ice cube can melt', rows['ice-cube']['sentence'])
        self.assertIn('dissolve a pinch of salt', rows['pinch']['sentence'])
        self.assertIn('evaporate at room temperature', rows['room']['sentence'])
        self.assertIn('Water vapor condensed on the outside', rows['cold-glass']['sentence'])
        self.assertIn('froze', rows['overnight']['sentence'])
        # 对比盐和水各自发生的变化，防止把留在盘里的盐说成蒸发了。
        self.assertIn('salt dissolves', rows['soup']['sentence'])
        self.assertIn('water evaporates', rows['surface']['sentence'])
        # 既要根据情境改换动词，也要根据时间线索改正同一动词的词形。
        self.assertNotEqual(melting.FAMILY[rows['sweet-tea']['wrong']], rows['sweet-tea']['family'])
        self.assertEqual(melting.FAMILY[rows['salt-pond']['wrong']], rows['salt-pond']['family'])

    def test_only_correct_sentences_spoken_and_no_script_fallback(self):
        quiz = melt_quiz.prepare_quiz(PHOTOS)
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
        source = json.loads(melt_quiz.DATA_PATH.read_text(encoding='utf-8'))
        for kind, change, error in [
            ('fill', {'answer': 'melted'}, '全部词形'),
            ('fill', {'hints': {'melting': '进行中', 'melts': '三单'}}, '至少要比较两种变化'),
            ('fill', {'hints': {'meltedx': '拼写', 'freeze': '结冰'}}, '应使用学过的词形'),
            ('fill', {'target': 'pair-air'}, '回看内容与动词不符'),
            ('fix', {'photo': 'missing'}, '找不到照片'),
            ('fix', {'photo': 'icecream'}, '使用不同的照片'),
            ('fix', {'wrong': 'condenses'}, '画线处应对应一个错项'),
            ('listen', {'answer': 'melted'}, '三种中文意思'),
            ('listen', {'sentence': 'The ice melted and the water froze.'}, '只含一个目标动词'),
        ]:
            with self.subTest(kind=kind, change=change):
                data = deepcopy(source)
                data[kind][0].update(change)
                with self.assertRaisesMessage(ImproperlyConfigured, error):
                    melt_quiz.validate_quiz(data, PHOTOS)
