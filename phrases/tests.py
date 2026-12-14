"""日常用语专题测试：数据契约、出题确定性、页面只读与 report 拒伪。"""
import json
import random
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from . import phrases
from .models import PhraseAnswer


class PhraseDataTests(SimpleTestCase):
    def test_schema_and_scale(self):
        data = phrases.load_data()
        self.assertEqual(data['schema_version'], 1)
        self.assertEqual(data['source']['name'], 'primary-english-phrases')
        self.assertGreaterEqual(len(data['items']), 400)
        self.assertGreaterEqual(len(data['scenarios']), 4)
        self.assertGreaterEqual(len(data['patterns']), 10)

    def test_items_unique_and_valid(self):
        data = phrases.load_data()
        ids = [item['id'] for item in data['items']]
        ens = [item['en'] for item in data['items']]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(ens), len(set(ens)))
        scenarios = {scenario['code'] for scenario in data['scenarios']}
        patterns = {pattern['code'] for pattern in data['patterns']} | {None}
        core = 0
        for item in data['items']:
            self.assertIn(item['scenario'], scenarios, item['id'])
            self.assertIn(item['pattern'], patterns, item['id'])
            self.assertIn(item['tier'], ('core', 'extended'), item['id'])
            self.assertTrue(item['en'] and item['zh'], item['id'])
            if item['tier'] == 'core':
                core += 1
                self.assertTrue(item['pattern'], item['id'])
        self.assertGreaterEqual(core, 50)

    def test_text_is_chinese_punctuation_and_tag_free(self):
        for item in phrases.load_data()['items']:
            for text in phrases._walk_strings(item):
                self.assertNotIn('"', text, item['id'])
                self.assertNotRegex(text, r'[\n\r]', item['id'])
                self.assertNotRegex(text, r'<[a-zA-Z]', item['id'])

    def test_practice_options_contain_answer(self):
        for item in phrases.practice_items():
            self.assertIn(item['en'], item['options'], item['id'])
            self.assertGreaterEqual(len(item['options']), 2, item['id'])
            self.assertLessEqual(len(item['options']), 4, item['id'])
            self.assertEqual(len(item['options']), len(set(item['options'])), item['id'])

    def test_option_set_is_deterministic(self):
        items = phrases.load_data()['items']
        first = phrases.option_forms(items[0], items)
        self.assertEqual(first, phrases.option_forms(items[0], items))

    def test_validate_rejects_drift(self):
        data = phrases.load_data()
        with self.assertRaises(ImproperlyConfigured):
            phrases.validate({**data, 'schema_version': 2})
        with self.assertRaises(ImproperlyConfigured):
            phrases.validate({**data, 'items': data['items'][:5]})
        broken = {**data['items'][0], 'scenario': 'u-nowhere'}
        with self.assertRaises(ImproperlyConfigured):
            phrases.validate({**data, 'items': [broken] + data['items'][1:]})


class PhraseRoundTests(SimpleTestCase):
    def test_seeded_round_is_reproducible(self):
        first = phrases.practice_round(random.Random('x1'))
        second = phrases.practice_round(random.Random('x1'))
        self.assertEqual(first['id'], second['id'])
        self.assertEqual(first['options'], second['options'])

    def test_round_comes_from_core_pool(self):
        pool = phrases.practice_pool()
        for _ in range(20):
            self.assertIn(phrases.practice_round(random.Random())['id'], pool)


class PhrasePageTests(TestCase):
    def test_page_renders_practice_and_both_filter_groups(self):
        response = self.client.get(reverse('phrases'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '日常用语')
        self.assertContains(response, 'data-phrases-option')
        self.assertContains(response, '<h2 id="phrase-pattern-heading">按句式</h2>', html=True)
        self.assertContains(response, '<h2 id="phrase-scenario-heading">按话题</h2>', html=True)
        self.assertContains(response, 'data-chip="all" aria-pressed="true">全部句式')
        self.assertContains(response, 'data-chip="all" aria-pressed="false">全部话题')
        self.assertEqual(response.context['total'], 627)
        self.assertEqual(response.context['core_count'], 171)

    def test_everyday_conversations_in_topics_and_practice(self):
        response = self.client.get(reverse('phrases'))
        topics = {s['code']: s['zh'] for s in response.context['scenarios']}
        for code, label, opening in (
            ('u-classroom', '借物', 'Can I borrow your pencil?'),
            ('u-shopping', '购物', 'Can I help you find anything?'),
            ('u-directions', '问路与方位', 'Excuse me, how do I get to the library?'),
        ):
            with self.subTest(topic=label):
                self.assertEqual(topics[code], label)
                items = [item for item in response.context['items'] if item['scenario'] == code]
                self.assertEqual(items[0]['en'], opening)
                dialogue = [item for item in items if item['unit'] is None]
                self.assertEqual(len(dialogue), 10)
                for line in dialogue:
                    self.assertIn(line['id'], phrases.practice_pool())

    def test_seeded_page_is_reproducible(self):
        first = self.client.get(reverse('phrases'), {'q_seed': 'abc'}).context['round']
        second = self.client.get(reverse('phrases'), {'q_seed': 'abc'}).context['round']
        self.assertEqual(first['id'], second['id'])
        self.assertEqual(first['options'], second['options'])

    def test_filtered_round_uses_the_visible_sentences_once_each(self):
        url = reverse('phrases')
        params = {'scenario': 'u-shopping', 'q_seed': 'shop'}
        expected = {row['id'] for row in phrases.load_data()['items'] if row['scenario'] == 'u-shopping'}
        seen = set()
        attempts = set()
        for _ in expected:
            page = self.client.get(url, params, HTTP_X_PHRASE_PANEL='practice')
            self.assertNotIn(settings.SESSION_COOKIE_NAME, page.cookies)
            self.assertNotContains(page, 'data-phrase-groups')
            self.assertEqual(page.context['practice_count'], len(expected))
            seen.add(page.context['round']['id'])
            attempts.add(page.context['attempt_id'])
            params = parse_qs(urlsplit(page.context['next_href']).query)
            self.assertEqual(params['scenario'], ['u-shopping'])
        self.assertEqual(seen, expected)
        self.assertEqual(len(attempts), len(expected))

    def test_search_matches_phrase_cards_and_survives_next(self):
        params = {'q': 'NOTEBOOK', 'scenario': 'u-shopping'}
        first = self.client.get(reverse('phrases'), params, HTTP_X_PHRASE_PANEL='results')
        self.assertEqual(first.context['visible_count'], 2)
        self.assertEqual(first.context['practice_count'], 2)
        self.assertContains(first, 'data-turn-toggle')
        self.assertNotContains(first, 'data-chip-row')
        query = parse_qs(urlsplit(first.context['next_href']).query)
        second = self.client.get(reverse('phrases'), query)
        self.assertEqual(second.context['query'], 'NOTEBOOK')
        self.assertIn('notebook', second.context['round']['en'])
        self.assertNotEqual(second.context['round']['id'], first.context['round']['id'])

    def test_single_match_and_non_sentences(self):
        url = reverse('phrases')
        single = self.client.get(url, {'q': '借用你的铅笔', 'pattern': 'can', 'step': '-1'})
        self.assertEqual(single.context['practice_count'], 1)
        self.assertEqual(single.context['round']['en'], 'Can I borrow your pencil?')
        self.assertContains(single, '再练这句')
        for query, count in [('play sports', 1), ('<not-found>', 0)]:
            page = self.client.get(url, {'scenario': 'u-sports', 'q': query})
            self.assertEqual(page.context['visible_count'], count)
            self.assertIsNone(page.context['round'])
            self.assertNotContains(page, 'data-phrases-option')
            self.assertNotContains(page, 'data-turn-toggle')
            self.assertNotContains(page, '<not-found>')
            self.assertContains(page, '在全部话题里搜')

    def test_page_is_read_only(self):
        response = self.client.get(reverse('phrases'))
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)


class PhraseReportTests(TestCase):
    def post_report(self, payload):
        payload = {'attempt_id': str(uuid4()), **payload}
        return self.client.post(reverse('phrases-report'), data=json.dumps(payload), HTTP_X_TOPIC_OWNER='guest',
                                content_type='application/json')

    def test_report_recomputes_correctness(self):
        item = phrases.practice_items()[0]
        response = self.post_report({'id': item['id'], 'chosen': item['en'], 'answer': item['en']})
        self.assertEqual(response.status_code, 200)
        record = PhraseAnswer.objects.get()
        self.assertTrue(record.correct)

    def test_report_ignores_frontend_verdict(self):
        item = phrases.practice_items()[0]
        self.post_report({'id': item['id'], 'chosen': item['en'], 'answer': item['en'], 'correct': False})
        self.assertTrue(PhraseAnswer.objects.get().correct)

    def test_report_rejects_fakes(self):
        item = phrases.practice_items()[0]
        self.assertEqual(self.post_report({'id': 'ph-notreal', 'chosen': item['en'], 'answer': item['en']}).status_code, 400)
        self.assertEqual(self.post_report({'id': item['id'], 'chosen': 'Not an option', 'answer': item['en']}).status_code, 400)
        self.assertEqual(self.post_report({'id': item['id'], 'chosen': item['en']}).status_code, 400)
        self.assertEqual(self.client.get(reverse('phrases-report')).status_code, 405)
        self.assertEqual(PhraseAnswer.objects.count(), 0)

    def test_guest_session_created_on_first_post(self):
        item = phrases.practice_items()[0]
        response = self.post_report({'id': item['id'], 'chosen': item['en'], 'answer': item['en']})
        self.assertIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertTrue(PhraseAnswer.objects.get().guest_key)


class PhraseAnswerModelTests(TestCase):
    def test_owner_exclusive_constraint(self):
        from accounts.models import User

        user = User.objects.create_user(username='kid', password='x' * 12)
        with transaction.atomic():
            with self.assertRaises(IntegrityError):
                PhraseAnswer.objects.create(user=user, guest_key='g-1', phrase='ph-1',
                                            chosen='a', answer='a', correct=True)

    def test_str(self):
        record = PhraseAnswer.objects.create(guest_key='g-1', phrase='ph-1', chosen='a', answer='b')
        self.assertIn('答错', str(record))
