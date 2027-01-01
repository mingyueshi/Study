import json
import uuid
from datetime import date, timedelta
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client, SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import TreeReviewAttempt
from .tree_review import by_id, parse_attempt, review_history
from .tree_skills import SKILLS


class ReviewSkillsTests(SimpleTestCase):
    def test_all_questions_have_a_review_focus_and_an_answer_the_server_can_mark(self):
        self.assertEqual({q['skill'] for q in by_id().values()}, SKILLS.keys())
        for key, question in by_id().items():
            data = {'event_id': uuid.uuid4().hex, 'owner': 'user-1', 'question_id': key,
                    'answer': question['answer'], 'hinted': False, 'daily_size': 5}
            if question['kind'] == 'correct':
                data['answer'] = {'mark': question['marks'][0], 'word': question['answer'], 'reason': 0}
            self.assertEqual(parse_attempt(data)[1]['outcome'], 'solo', key)
        for key, focus in [('form-happiness', 'y-i'), ('form-writer', 'drop-e'), ('form-running', 'double'),
                           ('form-unbelievable', 'negative'), ('form-researchers', 'plural'),
                           ('build-disagree', 'negative'), ('homophone-write', 'homophone')]:
            self.assertEqual(by_id()[key]['skill'], focus)
        for q in by_id().values():
            if q['kind'] == 'listen' and 'sheep' in q['choices']:
                self.assertEqual(q['skill'], 'long-short')
            if q['kind'] == 'transfer':
                self.assertNotRegex(SKILLS[q['skill']][1], rf"(?i)(?<![a-z]){q['word']}(?![a-z])")


class ReviewAdminTests(SimpleTestCase):
    def test_records_can_be_inspected_but_not_edited_in_admin(self):
        from django.contrib import admin
        from .models import TreeStudyVisit
        for model in (TreeReviewAttempt, TreeStudyVisit):
            model_admin = admin.site._registry[model]
            self.assertIn('owner_display', model_admin.list_display)
            for action in ('has_add_permission', 'has_change_permission', 'has_delete_permission'):
                self.assertFalse(getattr(model_admin, action)(None), (model, action))


class ReviewAccountTests(TestCase):
    page = '/words/tree/?root=practice'

    @classmethod
    def setUpTestData(cls):
        cls.learner = get_user_model().objects.create_user('review-one')
        cls.other = get_user_model().objects.create_user('review-two')

    def setUp(self):
        self.url = reverse('words-tree-attempt')
        self.client.force_login(self.learner)

    def attempt(self, **changes):
        return {'owner': f'user-{self.learner.pk}', 'event_id': uuid.uuid4().hex, 'question_id': 'spell-write',
                'hinted': False, 'answer': 'write', 'daily_size': 0, **changes}

    def send(self, data):
        return self.client.post(self.url, data, content_type='application/json')

    def test_typing_and_correction_are_marked_by_server(self):
        for key in ('fill-careless', 'reading-stronger'):
            word = by_id()[key]['answer']
            for value, hint, status in [('  ' + word.upper(), False, 'solo'), (word, True, 'help'),
                                        ('incorrect', False, 'miss')]:
                data = self.attempt(question_id=key, answer=value, hinted=hint)
                self.assertEqual(self.send(data).json()['outcome'], status)
        key = 'correct-running'
        correction = {'mark': 2, 'word': 'Running', 'reason': 0}
        for changes, status in [({}, 'solo'), ({'mark': 3}, 'solo'), ({'reason': 2}, 'miss'),
                                ({'mark': 0}, 'miss'), ({'word': 'runing'}, 'miss')]:
            data = self.attempt(question_id=key, answer={**correction, **changes})
            self.assertEqual(self.send(data).json()['outcome'], status)
        assisted = self.attempt(question_id=key, answer=correction, hinted=True)
        saved = self.send(assisted).json()
        self.assertEqual(saved['outcome'], 'help')
        self.assertEqual(self.send({**assisted, 'answer': dict(reversed(list(correction.items())))}).json(), saved)
        self.assertEqual(self.send({**assisted, 'answer': {**correction, 'mark': 3}}).status_code, 409)
        for invalid in ('running', None, {}, {**correction, 'extra': 0}, {**correction, 'word': ['running']},
                        {**correction, 'mark': False}, {**correction, 'mark': 6}, {**correction, 'mark': -1},
                        {**correction, 'reason': True}, {**correction, 'reason': 3}):
            self.assertEqual(self.send(self.attempt(question_id=key, answer=invalid)).status_code, 400)
        self.assertEqual(TreeReviewAttempt.objects.count(), 12)
        report = self.client.get(reverse('words-tree-growth'))
        self.assertEqual(report.context['day_count'], 12)
        self.assertEqual(report.context['families']['practised'], 3)
        self.assertNotContains(report, 'runing')

    def test_hint_source_is_saved_and_shown_apart_from_chosen_hints(self):
        # 朗读失败自动显示的提示与点开的提示分开保存，判分和复习间隔不变。
        spoken = self.send(self.attempt(hinted=True, hint_source='speech')).json()
        self.assertEqual((spoken['outcome'], spoken['step']), ('help', 0))
        self.assertEqual(TreeReviewAttempt.objects.get().hint_source, 'speech')
        self.assertEqual(self.send(self.attempt(hinted=True)).json()['outcome'], 'help')
        self.send(self.attempt(hint_source=''))
        self.assertEqual(list(TreeReviewAttempt.objects.order_by('pk').values_list('hint_source', flat=True)),
                         ['speech', 'click', ''])
        for source in ('click', 'speech', 'video', None, 1):
            self.assertEqual(self.send(self.attempt(hinted=False, hint_source=source)).status_code, 400)
        self.assertEqual(self.send(self.attempt(hinted=True, hint_source='video')).status_code, 400)
        # 同一事件的重试沿用首次的来源，不算冲突。
        data = self.attempt(hinted=True, hint_source='speech')
        first = self.send(data).json()
        self.assertEqual(self.send({**data, 'hint_source': 'click'}).json(), first)
        report = self.client.get(reverse('words-tree-growth'))
        self.assertEqual((report.context['current']['aided'], report.context['day_aided']), (2, 2))
        self.assertContains(report, '最近 7 天有 2 次作答是在设备无法朗读')
        self.assertContains(report, '因无法朗读看提示 2 次')

    def test_personal_review_data_is_protected_from_baseline_replacement(self):
        from config import base_data
        self.assertIn(TreeReviewAttempt._meta.db_table, base_data.PERSONAL)

    def test_guest_post_csrf_and_switch_of_owner(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
        self.client.logout()
        self.assertEqual(self.send(self.attempt()).status_code, 401)
        self.assertEqual(self.client.get(self.page).context['review_history'], [])
        self.client.force_login(self.other)
        self.assertEqual(self.send(self.attempt()).status_code, 409)
        browser = Client(enforce_csrf_checks=True)
        browser.force_login(self.learner)
        browser.get(self.page)
        self.assertEqual(browser.post(self.url, self.attempt(), content_type='application/json').status_code, 403)
        self.assertFalse(TreeReviewAttempt.objects.exists())
        token = browser.cookies[settings.CSRF_COOKIE_NAME].value
        response = browser.post(self.url, self.attempt(), content_type='application/json', HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, 200)
        self.assertIn('no-store', response['Cache-Control'])

    def test_owner_isolation_retry_and_conflicts(self):
        data = self.attempt(answer='WRONG', daily_size=8)
        first = self.send(data)
        self.assertEqual(first.json()['outcome'], 'miss')
        self.assertEqual(self.send(data).json(), first.json())
        for change in ({'answer': 'other'}, {'answer': 'write'}, {'hinted': True}, {'daily_size': 5}):
            self.assertEqual(self.send({**data, **change}).status_code, 409)
        self.assertEqual(TreeReviewAttempt.objects.count(), 1)
        self.assertEqual(self.client.get(self.page).context['review_history'][0]['daily_size'], 8)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.page).context['review_history'], [])
        response = self.send({**data, 'owner': f'user-{self.other.pk}', 'answer': 'write'})
        self.assertEqual(response.json()['outcome'], 'solo')
        self.assertEqual(review_history(self.learner)[0]['outcome'], 'miss')
        self.assertEqual(review_history(self.other)[0]['outcome'], 'solo')

    def test_rejects_spoofed_results_and_unknown_ids(self):
        for fields in ({'event_id': 'invalid'}, {'question_id': 'unknown'}, {'outcome': 'solo'},
                       {'answer': 'two words'}, {'answer': 1}, {'daily_size': 4}, {'daily_size': 11},
                       {'hinted': 1}, {'question_id': 'build-runner', 'answer': 'run'},
                       {'question_id': 'homophone-write', 'answer': 'wrist'},
                       {'question_id': 'picture-sunflower', 'answer': 'sun'},
                       {'question_id': 'split-toothbrush', 'answer': 'toothbrush'},
                       {'question_id': 'context-raincoat', 'answer': 'rain'},
                       {'question_id': 'transfer-running', 'answer': 'another'}):
            self.assertEqual(self.send(self.attempt(**fields)).status_code, 400, fields)
        for body in (b'[]', b'{', b'null', b'{}'):
            self.assertEqual(self.send(body).status_code, 400)
        self.assertEqual(self.send(b'x' * 2049).status_code, 413)
        self.assertEqual(TreeReviewAttempt.objects.count(), 0)

    def test_compound_scoring_and_correction_order_across_devices(self):
        for qid, answer, hint, expected in [
            ('picture-sunflower', 'flowersun', False, 'miss'),
            ('picture-sunflower', 'sunflower', True, 'help'),
            ('split-toothbrush', 'tooth + brush', False, 'solo'),
            ('context-raincoat', 'raincoat', False, 'solo'),
            ('form-planning', 'planned', False, 'miss'),
            ('form-planning', 'planning', False, 'solo'),
            ('transfer-running', 'running', True, 'help'),
            ('transfer-swimming', 'swimming', False, 'solo'),
        ]:
            response = self.send(self.attempt(question_id=qid, answer=answer, hinted=hint))
            self.assertEqual(response.json()['outcome'], expected)
        device = Client()
        device.force_login(self.learner)
        recent = device.get(self.page).context['review_history']
        self.assertEqual([(row['question_id'], row['outcome']) for row in recent[:4]], [
            ('transfer-swimming', 'solo'), ('transfer-running', 'help'),
            ('form-planning', 'solo'), ('form-planning', 'miss'),
        ])

    def test_repeated_answers_do_not_move_the_due_date_or_erase_daily_progress(self):
        first = date(2026, 12, 1)
        for offset, interval in [(0, 1), (1, 3), (4, 7), (11, 14), (25, 30)]:
            day = first + timedelta(days=offset)
            with patch('words.tree_review.timezone.localdate', return_value=day):
                result = self.send(self.attempt(daily_size=5)).json()
                self.assertEqual(result['due'], (day + timedelta(days=interval)).isoformat())
        with patch('words.tree_review.timezone.localdate', return_value=day):
            for _ in range(12):
                self.assertEqual(self.send(self.attempt()).json()['due'], '2027-01-25')
            rows = review_history(self.learner)
            self.assertEqual(len(rows), 11)
            self.assertEqual(rows[0]['step'], 5)
            self.assertEqual(rows[-1]['daily_size'], 5)
            self.assertEqual(self.send(self.attempt(hinted=True)).json()['outcome'], 'help')
            self.assertEqual(self.send(self.attempt()).json()['due'], '2026-12-27')
        with patch('words.tree_review.timezone.localdate', return_value=day + timedelta(days=1)):
            self.assertEqual(len(review_history(self.learner)), 10)
            self.assertEqual(self.send(self.attempt()).json()['step'], 1)
            self.assertEqual(self.send(self.attempt(answer='abc')).json()['step'], 0)

    def test_mixed_answers_do_not_store_typed_text_or_return_private_metadata(self):
        for q, answer, hinted, expected in [
            ('spell-write', ' WriTE ', False, 'solo'), ('build-runner', 'errunn', False, 'miss'),
            ('homophone-write', 'write', True, 'help'), ('spell-write', 'personalname', False, 'miss'),
        ]:
            response = self.send(self.attempt(question_id=q, answer=answer, hinted=hinted))
            self.assertEqual(response.json()['outcome'], expected)
        with self.assertNumQueries(1):
            history = review_history(self.learner)
        self.assertEqual(len(history), 4)
        self.assertEqual(history[0]['day'], timezone.localdate())
        self.assertNotIn('fingerprint', json.dumps(history, default=str))
        self.assertNotIn('personalname', str(list(TreeReviewAttempt.objects.values())))
