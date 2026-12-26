from datetime import date
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, OperationalError, transaction
from django.test import Client, TestCase
from django.urls import reverse

from config import base_data
from . import tree_lab
from .models import TreeReviewAttempt, TreeStudyVisit
from .tree_visits import visit_catalog


class TreeVisitsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.learner = get_user_model().objects.create_user('tree-visit-first')
        cls.other = get_user_model().objects.create_user('tree-visit-second')

    def setUp(self):
        self.url = reverse('words-tree-visit')
        self.client.force_login(self.learner)
        self.item = {'root': 'family', 'reference': 'happy', 'owner': f'user-{self.learner.pk}'}

    def post(self, **changes):
        return self.client.post(self.url, {**self.item, **changes}, content_type='application/json')

    def test_catalog_uses_only_lesson_units_and_reopens_each_mode(self):
        self.assertIn(TreeStudyVisit._meta.db_table, base_data.PERSONAL)
        catalog = visit_catalog()
        self.assertEqual({ref for root, ref in catalog if root == 'lab'}, tree_lab.load_data()[0].keys())
        for (root, ref), lesson in catalog.items():
            url = urlsplit(lesson['url'])
            self.assertEqual((url.netloc, url.path), ('', reverse('words-tree')))
            self.assertEqual(parse_qs(url.query)['root'], [root])
            self.assertNotIn('q', parse_qs(url.query))
            self.assertTrue(lesson['label'])
            self.assertLessEqual(len(ref), TreeStudyVisit._meta.get_field('reference').max_length)
        for root, ref in [
            ('spelling', 'spelling-at'), ('morphology', 'morph-prefix-un'), ('compound', 'sunflower'),
            ('lab', 'happy'), ('family', 'happy'), ('contrast', 'contrast-right-write'),
        ]:
            with self.subTest(root=root):
                page = self.client.get(catalog[root, ref]['url'])
                self.assertContains(page, 'data-tree-visit=')
                self.assertContains(page, 'words/tree_visits.js')
                if root in ('spelling', 'morphology'):
                    self.assertEqual(page.context['active_branch'], ref)
                else:
                    self.assertContains(page, f'data-reference="{ref}"')
        self.assertFalse(TreeStudyVisit.objects.exists())

    def test_lesson_search_does_not_count_default_lesson_as_selected(self):
        results = self.client.get('/words/tree/?root=family&q=happy')
        self.assertContains(results, 'data-search-only')
        selection = self.client.get(results.context['search_results'][0]['url'])
        self.assertNotContains(selection, 'data-search-only')
        self.assertContains(selection, 'data-reference="happy"')
        self.assertFalse(TreeStudyVisit.objects.exists())

    def test_no_tracking_on_exercise_search_results_unknown_or_guest(self):
        for params in ['root=practice', 'root=explore&q=happy', 'root=compound&word=notfound',
                       'root=compound&left=sun&right=brush', 'root=lab&base=happy&prefix=im',
                       'root=lab&base=happy&prefix=re', 'root=lab&base=unknown']:
            response = self.client.get('/words/tree/?' + params)
            self.assertNotContains(response, 'data-tree-visit=', msg_prefix=params)
        self.client.logout()
        self.assertNotContains(self.client.get('/words/tree/?root=family'), 'data-tree-visit=')
        self.assertFalse(TreeStudyVisit.objects.exists())

    def test_only_current_login_can_post_and_requires_csrf(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
        self.client.logout()
        self.assertEqual(self.post().status_code, 401)
        self.client.force_login(self.other)
        self.assertEqual(self.post().status_code, 409)
        browser = Client(enforce_csrf_checks=True)
        browser.force_login(self.learner)
        browser.get('/words/tree/?root=family')
        self.assertEqual(browser.post(self.url, self.item, content_type='application/json').status_code, 403)
        self.assertFalse(TreeStudyVisit.objects.exists())
        token = browser.cookies[settings.CSRF_COOKIE_NAME].value
        response = browser.post(self.url, self.item, content_type='application/json', HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, 200)
        self.assertIn('no-store', response['Cache-Control'])

    def test_only_current_courses_no_queries_client_dates_or_scores(self):
        for changes in [
            {'root': 'practice'}, {'root': 'foo'}, {'root': 'morphology', 'reference': 'morph-prefix'},
            {'reference': 'notfound'}, {'reference': []}, {'root': None}, {'owner': 1},
            {'day': '2026-12-01'}, {'outcome': 'solo'}, {'q': 'private'}, {'reference': 'happy?search'},
        ]:
            self.assertEqual(self.post(**changes).status_code, 400, changes)
        for payload in (b'{}', b'[', b'[]', b'\xff'):
            self.assertEqual(self.client.post(self.url, payload, content_type='application/json').status_code, 400)
        self.assertEqual(self.client.post(self.url, b'x' * 1025, content_type='application/json').status_code, 413)
        self.assertFalse(TreeStudyVisit.objects.exists())

    def test_daily_dedup_respects_root_account_and_server_date_without_credit(self):
        first, second = date(2026, 12, 25), date(2026, 12, 26)
        with patch('words.tree_visits.timezone.localdate', return_value=first):
            self.assertEqual(self.post().json(), {'day': first.isoformat(), 'root': 'family', 'reference': 'happy'})
            self.assertEqual(self.post().status_code, 200)
            self.assertEqual(self.post(root='lab').status_code, 200)
            self.assertEqual(self.post(reference='care').status_code, 200)
            self.assertEqual(TreeStudyVisit.objects.count(), 3)
            with self.assertRaises(IntegrityError), transaction.atomic():
                TreeStudyVisit.objects.create(user=self.learner, day=first, root='family', reference='happy')
        with patch('words.tree_visits.timezone.localdate', return_value=second):
            self.assertEqual(self.post().status_code, 200)
            self.client.force_login(self.other)
            self.assertEqual(self.post(owner=f'user-{self.other.pk}').status_code, 200)
        self.assertEqual(TreeStudyVisit.objects.filter(user=self.learner).count(), 4)
        self.assertEqual(TreeStudyVisit.objects.filter(user=self.other).count(), 1)
        self.assertFalse(TreeReviewAttempt.objects.exists())

    def test_database_unavailable_does_not_claim_success(self):
        with patch.object(TreeStudyVisit.objects, 'get_or_create', side_effect=OperationalError):
            self.assertEqual(self.post().status_code, 503)
        self.assertFalse(TreeStudyVisit.objects.exists())
