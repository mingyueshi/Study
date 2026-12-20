import json
from copy import deepcopy

from django.core.exceptions import ImproperlyConfigured
from django.template.loader import render_to_string
from django.test import SimpleTestCase

from .go_practice import DATA_PATH, prepare_practice, validate_practice

PHOTOS = {name: {'src': f'english_go/photos/{name}.jpg', 'alt': '场景图'}
          for name in 'home classroom school park swim walk bus bike camp picnic'.split()}
ROUTES = [{'id': name, 'title': name, 'pattern': 'go ...', 'rule': f'回看路线 {name}'}
          for name in ('adverb', 'purpose', 'place', 'ing', 'for-on', 'by')]


class GoPracticeTests(SimpleTestCase):
    def test_each_mode_visits_all_six_routes(self):
        practice = prepare_practice(PHOTOS, ROUTES)
        self.assertEqual(len(practice['questions']), 18)
        for group in practice['groups']:
            self.assertEqual({q['route'] for q in group['questions']}, {r['id'] for r in ROUTES})
        for q in practice['questions']:
            with self.subTest(q['id']):
                self.assertNotIn('___', q['sentence'])
                self.assertEqual(q['sentence'].count(q['phrase']), 1)
                self.assertEqual([c['value'] for c in q['choices'] if not c['hint']], [q['answer']])
                self.assertEqual(len({c['value'] for c in q['choices']}), 3)
                self.assertEqual(q['review']['id'], q['route'])
                if q['kind'] == 'listen':
                    self.assertEqual(q['meaning'], q['answer'])
                else:
                    self.assertEqual(q['phrase'], q['answer'])

    def test_practice_with_local_review_and_noscript_answers(self):
        html = render_to_string('english_go/_practice.html', {'practice': prepare_practice(PHOTOS, ROUTES)})
        self.assertIn('id="practice"', html)
        self.assertEqual(html.count('data-go-question='), 18)
        self.assertEqual(html.count('data-go-choice='), 54)
        self.assertEqual(html.count('data-go-transcript'), 6)
        self.assertEqual(html.count('data-go-say='), 24)
        self.assertEqual(html.split('<noscript>')[1].count('核对答案'), 18)
        self.assertIn('data-go-say="Lily goes to the school to pick up her little brother."', html)
        for route in ROUTES:
            key = route['id']
            self.assertEqual(html.count(f'href="?route={key}#routes" data-go-review="{key}"'), 3)
            self.assertIn(route['rule'], html)

    def test_rejects_mismatched_practice(self):
        data = json.loads(DATA_PATH.read_text(encoding='utf-8'))
        for i, change, fragment in [
            (0, {'photo': 'missing'}, '照片不存在'),
            (0, {'id': 'study'}, 'ID 重复'),
            (0, {'route': 'missing'}, '路线不存在'),
            (0, {'phrase': 'go to school'}, '路线不符'),
            (0, {'en': 'We ___, then ___.'}, '独立空位'),
            (0, {'en': 'We ___ 然后走了。'}, '独立空位'),
            (0, {'hints': {'go home': '直接跟', 'go to home': '省去 to'}}, '唯一答案'),
            (0, {'hints': {'go to home': '再试', 'go to school': '再试'}}, '不同线索'),
            (1, {'meaning': 'school'}, '唯一答案'),
            (2, {'wrong': 'on foot'}, '错误搭配'),
        ]:
            with self.subTest(i=i, change=change):
                broken = deepcopy(data)
                broken['groups'][i]['questions'][0].update(change)
                with self.assertRaisesMessage(ImproperlyConfigured, fragment):
                    validate_practice(broken, PHOTOS, ROUTES)
        data['groups'][0]['questions'].pop()
        with self.assertRaisesMessage(ImproperlyConfigured, '六条路各出一道题'):
            validate_practice(data, PHOTOS, ROUTES)
