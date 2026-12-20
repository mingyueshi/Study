import json
from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase

from . import looking, looking_quiz

PHOTOS = {name: {'src': f'english_looking/photos/{name}.jpg', 'alt': '观察照片'}
          for name in 'bird butterfly frog blackboard football book museum cat tv cinema doctor map root sprout flower'.split()}


def base_quiz():
    quiz = json.loads(looking.DATA_PATH.read_text(encoding='utf-8'))['quiz']
    quiz['questions'] = [looking._question(q, i) for i, q in enumerate(quiz['questions'], 1)]
    return quiz


class LookingQuizTests(SimpleTestCase):
    def test_keeps_originals_and_enriches_them_by_id(self):
        base = base_quiz()
        base['questions'].reverse()
        quiz = looking_quiz.prepare_quiz(base, PHOTOS, looking.VERBS)
        self.assertEqual([len(g['questions']) for g in quiz['groups']], [12, 6, 6])
        self.assertEqual(len(quiz['questions']), 24)
        for old, new in zip(base['questions'], quiz['questions']):
            self.assertEqual({key: new[key] for key in old}, old)
        for group in quiz['groups']:
            self.assertEqual({q['verb'] for q in group['questions']}, set(looking.VERBS))
        for q in quiz['questions']:
            self.assertEqual(len(q['choices']), 3)
            self.assertEqual([c['word'] for c in q['choices'] if not c['hint']], [q['answer']])
            self.assertEqual(q['sentence'], q['en'].replace('___', q['answer']))
        by_id = {q['id']: q for q in quiz['questions']}
        self.assertEqual(by_id['way']['target'], 'pair-map')
        self.assertEqual(by_id['clinic']['target'], 'pair-visit-see')

    def test_article_and_noscript_options(self):
        quiz = looking_quiz.prepare_quiz(base_quiz(), PHOTOS, looking.VERBS)
        html = render_to_string('english_looking/_quiz.html', {'quiz': quiz})
        self.assertEqual(html.count('data-lk-question='), 24)
        self.assertEqual(html.count('data-lk-option='), 72)
        self.assertEqual(html.count('data-lk-transcript'), 6)
        self.assertEqual(html.count('data-lk-say='), 30)
        for q in quiz['questions']:
            self.assertIn(f'href="#{q["target"]}" data-lk-review', html)
        answers = html.split('<noscript>')[1]
        self.assertEqual(answers.count('核对答案'), 24)
        self.assertIn('去看病', answers)

    def test_checks_feedback_targets_and_coverage(self):
        source = json.loads(looking_quiz.DATA_PATH.read_text(encoding='utf-8'))
        for section, key, change, error in [
            ('fill', 'board', {'hints': {'see': '提示', 'look': '别的提示'}}, '选项与错项提示不匹配'),
            ('fill', 'board', {'hints': {'see': '再试', 'watch': '再试'}}, '两个不同的错项提示'),
            ('photo', 0, {'id': 'light'}, 'ID 缺失或重复'),
            ('photo', 0, {'photo': 'missing'}, '找不到照片'),
            ('photo', 0, {'en': 'Can you see ___?'}, '只能考一个'),
            ('photo', 0, {'en': '___ or ___?'}, '英文空位'),
            ('listen', 0, {'target': 'pair-map'}, '回看的内容与动词不符'),
            ('listen', 0, {'meanings': {}}, '三个不同的中文说法'),
        ]:
            with self.subTest(change=change):
                broken = deepcopy(source)
                broken[section][key].update(change)
                with self.assertRaisesMessage(ImproperlyConfigured, error):
                    looking_quiz.validate_quiz(base_quiz(), PHOTOS, looking.VERBS, broken)
        source['listen'].pop()
        with self.assertRaisesMessage(ImproperlyConfigured, '每个动词各出一题'):
            looking_quiz.validate_quiz(base_quiz(), PHOTOS, looking.VERBS, source)
