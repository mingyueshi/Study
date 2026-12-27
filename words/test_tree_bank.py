import gzip
from hashlib import sha256

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .tree_bank import practice_bank, practice_passages
from .tree_growth import question_index
from .tree_mastery import usage_clues, usage_pairs
from .tree_practice import get_questions


class PracticeBankTests(SimpleTestCase):
    def test_version_covers_every_public_field_and_html_only_has_a_sample(self):
        page = self.client.get(reverse('words-tree'), {'root': 'practice', 'question': 'spell-cat'})
        url = page.context['practice_bank_url']
        self.assertContains(page, f'data-bank-url="{url}"')
        self.assertContains(page, 'tree-history-data')
        self.assertNotContains(page, 'tree-question-data')
        self.assertNotContains(page, 'usage-compound-toothbrush')
        response = self.client.get(url)
        self.assertEqual(response['Content-Type'], 'application/json')
        self.assertEqual(url, reverse('words-tree-bank', args=[sha256(response.content).hexdigest()[:20]]))
        self.assertEqual(response.json(), {
            'questions': list(get_questions()), 'clues': usage_clues(), 'passages': practice_passages(),
            'usagePairs': {qid: link['id'] for qid, link in usage_pairs(question_index()[0]).items()},
        })

    def test_gzip_caching_and_version_mismatch(self):
        url = reverse('words-tree-bank', args=[practice_bank().version])
        raw = self.client.get(url, HTTP_ACCEPT_ENCODING='br, gzip;q=0')
        self.assertNotIn('Content-Encoding', raw)
        packed = self.client.get(url, HTTP_ACCEPT_ENCODING='gzip, deflate, br')
        self.assertEqual(packed['Content-Encoding'], 'gzip')
        self.assertLess(len(packed.content), len(raw.content))
        self.assertEqual(gzip.decompress(packed.content), raw.content)
        self.assertEqual(raw['ETag'], packed['ETag'])
        cached = self.client.get(url, HTTP_IF_NONE_MATCH=raw['ETag'])
        self.assertEqual((cached.status_code, cached.content), (304, b''))
        for response in (raw, packed, cached):
            self.assertEqual(response['Vary'], 'Accept-Encoding')
            self.assertIn('immutable', response['Cache-Control'])
        missing = self.client.get(reverse('words-tree-bank', args=['old']), HTTP_IF_NONE_MATCH=raw['ETag'])
        self.assertEqual(missing.status_code, 404)
        self.assertIn('no-store', missing['Cache-Control'])
        self.assertEqual(self.client.post(url).status_code, 405)


class BankPrivacyTests(TestCase):
    def test_account_and_guest_share_course_bytes_only(self):
        page_url = reverse('words-tree', query={'root': 'practice', 'kind': 'usage'})
        guest = self.client.get(page_url)
        url = guest.context['practice_bank_url']
        public = self.client.get(url)
        user = get_user_model().objects.create_user(username='bank-reader')
        self.client.force_login(user)
        page = self.client.get(page_url)
        self.assertEqual(page.context['practice_bank_url'], url)
        self.assertContains(page, f'data-owner="user-{user.pk}"')
        for html in (page, guest):
            self.assertIn('private', html['Cache-Control'])
            self.assertIn('no-store', html['Cache-Control'])
        signed_in = self.client.get(url)
        self.assertEqual(signed_in.content, public.content)
        self.assertIn('public', signed_in['Cache-Control'])
        self.assertFalse(signed_in.cookies)
        self.assertEqual(signed_in['Vary'], 'Accept-Encoding')
        self.assertEqual(set(signed_in.json()), {'questions', 'passages', 'clues', 'usagePairs'})
