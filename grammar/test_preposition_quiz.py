import json
from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase
from django.urls import reverse

from .preposition_quiz import QUIZ_PATH, prepare_quiz, validate_quiz


class PrepositionQuizTests(SimpleTestCase):
    def setUp(self):
        self.data = json.loads(QUIZ_PATH.read_text(encoding='utf-8'))
        self.photos = json.loads(QUIZ_PATH.with_name('english-prepositions-photos.json').read_text(encoding='utf-8'))
        self.targets = {q['target'] for group in self.data['groups'] for q in group['questions']}

    def test_complete_sentences_and_unique_options(self):
        quiz = prepare_quiz(self.photos, self.targets)
        self.assertEqual([len(group['questions']) for group in quiz['groups']], [6, 4, 8, 6])
        self.assertEqual(len(quiz['questions']), 24)
        for q in quiz['questions']:
            with self.subTest(q['id']):
                self.assertNotIn('___', q['sentence'])
                self.assertNotIn('none', q['sentence'])
                self.assertNotIn('  ', q['sentence'])
                self.assertEqual([o['value'] for o in q['options'] if not o['hint']], [q['answer']])
                self.assertEqual(len({o['value'] for o in q['options']}), len(q['options']))
                if q['kind'] == 'fix':
                    self.assertEqual([t['word'] for t in q['tokens'] if t['error']], [q['wrong']])
                if q['kind'] == 'listen':
                    self.assertTrue(all(o['image'] for o in q['options']))
        by_id = {q['id']: q['sentence'] for q in quiz['questions']}
        self.assertEqual(by_id['every'], 'I walk my dog every morning.')
        self.assertEqual(by_id['next'], 'We have a test next Monday.')
        self.assertEqual(by_id['morning'], 'Our class will visit the zoo on Monday morning.')

    def test_links_and_text_fallback_on_actual_page(self):
        response = self.client.get(reverse('english-prepositions'))
        self.assertContains(response, 'data-prep-question=', count=24)
        self.assertContains(response, 'data-pq-error', count=6)
        self.assertContains(response, '看听力原文', count=4)
        self.assertContains(response, '核对答案</summary>', count=24)
        for target in self.targets:
            self.assertContains(response, f'id="{target}"', count=1)
            self.assertContains(response, f'href="#{target}" data-pq-link')

    def test_rejects_invalid_courses_before_render(self):
        for group, bad, fragment in [
            (0, {'photo': 'missing'}, '实景照片'),
            (0, {'target': 'missing'}, '回看位置'),
            (0, {'id': 'apple'}, 'ID 重复'),
            (1, {'answer': 'missing'}, '听音选图缺照片'),
            (1, {'en': 'My bag is on the train.'}, '原文与答案照片不匹配'),
            (1, {'hints': {'boat': '坐船', 'bus': '坐车'}}, '听音选图缺照片'),
            (2, {'en': 'The cat is ___ the ___.'}, '独立的空位'),
            (2, {'en': 'It is ___ the bag on the floor.'}, '只考一个介词'),
            (2, {'answer': 'under'}, '备选介词不完整'),
            (2, {'hints': {'on': '再试', 'at': '再试'}}, '线索'),
            (2, {'hints': {'in': '在里面', 'at': '在某处'}}, '线索'),
            (3, {'wrong': 'at'}, '用错的介词'),
        ]:
            with self.subTest(group=group, bad=bad):
                data = deepcopy(self.data)
                data['groups'][group]['questions'][0].update(bad)
                with self.assertRaisesMessage(ImproperlyConfigured, fragment):
                    validate_quiz(data, self.photos, self.targets)
