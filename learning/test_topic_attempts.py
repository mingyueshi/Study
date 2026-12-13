"""共用单题提交契约覆盖四个实际入口，包括局部换题。"""
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from hanzi.models import PolyphoneAnswer
from hanzi.polyphones import starter_questions
from heritages.heritage import quiz_pool_ids
from heritages.models import HeritageAnswer
from incentives.models import PointEvent
from phrases.models import PhraseAnswer
from phrases.phrases import practice_items
from plurals.models import PluralAnswer


class TopicAttemptTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(username='topic-player')
        item = practice_items()[0]
        reading = starter_questions()[0]
        options = sorted(quiz_pool_ids())[:4]
        cls.cases = [
            ('phrases-report', PhraseAnswer, 'phrase_correct',
             {'id': item['id'], 'chosen': item['en'], 'answer': item['en']},
             next(opt for opt in item['options'] if opt != item['en'])),
            ('plurals-report', PluralAnswer, 'plural_correct',
             {'singular': 'man', 'chosen': 'men', 'answer': 'men'}, 'mans'),
            ('hanzi-polyphones-report', PolyphoneAnswer, 'polyphone_correct',
             {'char': reading['char'], 'word': reading['word'], 'chosen': reading['answer'],
              'answer': reading['answer']},
             next(opt['pinyin'] for opt in reading['options'] if opt['pinyin'] != reading['answer'])),
            ('heritages-report', HeritageAnswer, 'heritage_correct',
             {'site': options[0], 'chosen': options[0], 'options': options}, options[1]),
        ]

    def test_new_page_or_fragment_mints_new_attempt_even_with_same_seed(self):
        for entry in ('phrases', 'plurals', 'hanzi-polyphones', 'heritages-quiz'):
            with self.subTest(entry=entry):
                query = {'q_seed': 'fixed'}
                if entry == 'hanzi-polyphones':
                    query['part'] = 'practice'
                first = self.client.get(reverse(entry), query)
                second = self.client.get(reverse(entry), query)
                self.assertContains(first, f'data-attempt-id="{first.context["attempt_id"]}"')
                self.assertContains(first, 'data-topic-owner="guest"')
                self.assertNotEqual(first.context['attempt_id'], second.context['attempt_id'])

    def test_first_submission_after_switch_login_or_logout_is_rejected(self):
        other = get_user_model().objects.create_user(username='another-player')
        for route, model, code, body, _ in self.cases:
            with self.subTest(route=route):
                entry = route.removesuffix('-report')
                url = reverse('heritages-quiz' if entry == 'heritages' else entry)
                query = {'part': 'practice'} if entry == 'hanzi-polyphones' else {}
                client = Client()

                def load():
                    page = client.get(url, query)
                    owner = page.context['topic_owner']
                    self.assertContains(page, f'data-topic-owner="{owner}"')
                    return owner, dict(body, attempt_id=str(page.context['attempt_id']))

                def reject(previous):
                    owner, payload = previous
                    response = client.post(reverse(route), payload, content_type='application/json',
                                           HTTP_X_TOPIC_OWNER=owner)
                    self.assertEqual(response.status_code, 409)
                    self.assertEqual(response.json()['code'], 'owner_changed')

                guest = load()
                client.force_login(self.user)
                reject(guest)
                first = load()
                client.logout()
                reject(first)
                client.force_login(other)
                reject(first)
                self.assertFalse(model.objects.exists())
                self.assertFalse(PointEvent.objects.filter(code=code).exists())
                current, payload = load()
                self.assertEqual(current, f'user-{other.pk}')
                response = client.post(reverse(route), payload, content_type='application/json',
                                       HTTP_X_TOPIC_OWNER=current)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(model.objects.get().user_id, other.pk)

    def test_retry_does_not_reaward_and_repractice_counts(self):
        self.client.force_login(self.user)
        self.client.defaults['HTTP_X_TOPIC_OWNER'] = f'user-{self.user.pk}'
        for route, model, code, body, wrong in self.cases:
            with self.subTest(route=route):
                url = reverse(route)
                payload = dict(body, attempt_id=str(uuid4()))
                first = self.client.post(url, payload, content_type='application/json')
                self.assertTrue(first.json()['ok'])
                self.assertIn('rewards', first.json())
                replay = self.client.post(url, payload, content_type='application/json')
                self.assertEqual(replay.json(), {'ok': True})
                changed = self.client.post(url, dict(payload, chosen=wrong), content_type='application/json')
                self.assertEqual(changed.status_code, 409)
                self.assertEqual(Client(HTTP_X_TOPIC_OWNER='guest').post(url, payload, content_type='application/json').status_code, 409)
                if 'options' in payload:
                    reordered = dict(payload, options=payload['options'][::-1])
                    self.assertEqual(self.client.post(url, reordered, content_type='application/json').status_code, 409)
                self.assertTrue(model.objects.get().correct)
                awards = PointEvent.objects.filter(user=self.user, code=code)
                self.assertEqual(awards.count(), 1)
                payload['attempt_id'] = str(uuid4())
                self.client.post(url, payload, content_type='application/json')
                self.assertEqual(model.objects.count(), 2)
                self.assertEqual(awards.count(), 2)

    def test_guest_incorrect_attempt_replays_without_extra_record(self):
        self.client.defaults['HTTP_X_TOPIC_OWNER'] = 'guest'
        for route, model, _, body, wrong in self.cases:
            with self.subTest(route=route):
                payload = dict(body, attempt_id=str(uuid4()), chosen=wrong)
                for _ in range(2):
                    response = self.client.post(reverse(route), payload, content_type='application/json')
                    self.assertEqual(response.status_code, 200)
                self.assertFalse(model.objects.get().correct)

    def test_missing_or_invalid_identity_and_changed_answer_do_not_write(self):
        self.client.defaults['HTTP_X_TOPIC_OWNER'] = 'guest'
        for route, model, _, body, wrong in self.cases:
            with self.subTest(route=route):
                invalid = [[], body, dict(body, attempt_id='invalid')]
                if 'answer' in body:
                    invalid.append(dict(body, chosen=wrong, answer=wrong, attempt_id=str(uuid4())))
                for payload in invalid:
                    response = self.client.post(reverse(route), payload, content_type='application/json')
                    self.assertEqual(response.status_code, 400)
                self.assertFalse(model.objects.exists())
