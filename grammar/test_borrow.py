import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import borrow


class BorrowTopicTests(SimpleTestCase):
    def test_overview_and_cards_are_read_only_and_agree(self):
        url = reverse('english-borrow')
        response = self.client.get(url)
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assertEqual(self.client.head(url).status_code, 200)
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, 'data-sidebar-layout=".sp-sidebar"')
        html = response.content.decode()
        self.assertLess(html.index('id="overview"'), html.index('id="exchange"'))
        topic = response.context
        self.assertEqual([(row['word'], row['ipa'], row['past']) for row in topic['overview']], [
            ('borrow', 'ˈbɑːr.oʊ', 'borrowed'), ('lend', 'lend', 'lent'),
            ('keep', 'kiːp', 'kept'), ('return', 'rɪˈtɝːn', 'returned'),
        ])
        for row, card in zip(topic['overview'], topic['words']['cards']):
            self.assertEqual(row['word'], card['id'])
            self.assertIn(row['example'], topic['phrases'])
            self.assertNotContains(response, f'data-sp-say="{escape(card["wrong"]["bad"])}"')
        self.assertEqual(len(topic['phrases']), 16)
        self.assertEqual(len(topic['extensions']), 2)
        self.assertContains(response, 'data-sp-quiz="borrow-quiz"')
        self.assertContains(response, 'data-sp-question=', count=24)
        for question in topic['quiz']['questions']:
            self.assertContains(response, f'id="{question["target"]}"', count=1)

    def test_one_transaction_from_two_subjects_and_two_tenses(self):
        response = self.client.get(reverse('english-borrow'))
        for exchange in response.context['exchanges']:
            user, owner, item = exchange['user'], exchange['owner'], exchange['item']
            self.assertNotEqual(user, owner)
            first, second = exchange['requests']
            self.assertEqual(first['en'], f'Can I borrow your {exchange["id"]}?')
            self.assertEqual(second['en'], f'Can you lend me your {exchange["id"]}?')
            self.assertEqual([line['en'] for line in exchange['reports']],
                             [f'{user} borrowed {item} from {owner}.', f'{owner} lent {item} to {user}.'])
        self.assertContains(response, 'data-loan-line=', count=12)
        self.assertContains(response, 'data-loan-answer', count=12)
        self.assertContains(response, 'id="pair-back"', count=1)

    def test_textbook_origin_and_photo_credits(self):
        response = self.client.get(reverse('english-borrow'))
        reading = response.context['reading']
        data = borrow.DATA_PATH.with_name('english-data.js').read_text(encoding='utf-8')
        story = data.split("id: '4a-u1-d3'", 1)[1].split("id: '4a-u2-d1'", 1)[0]
        line = reading['original']
        self.assertIn(f"en: '{line['en']}', zh: '{line['zh']}'", story)
        self.assertNotIn(reading['parallel']['en'], story)
        self.assertContains(response, '自编对照')
        self.assertContains(response, '/books/primary-english-first/?unit=4a-u1&amp;tab=texts')
        self.assertEqual(len(response.context['photos']), 10)
        for key, photo in response.context['photos'].items():
            self.assertContains(response, photo['src'])
            self.assertContains(response, f'id="credit-{key}"', count=1)
            self.assertContains(response, f'href="#credit-{key}"')
            for field in ('url', 'license_url'):
                self.assertContains(response, f'href="{escape(photo[field])}"')

    def test_rejects_swapped_objects_and_inconsistent_references(self):
        for change, error in [
            (lambda d: d['exchanges'][0].update(user='Leo'), '借还双方'),
            (lambda d: d['exchanges'][1].update(item='a ruler'), '物品'),
            (lambda d: d['exchanges'][2]['translations'].pop(), '请求和回述'),
            (lambda d: d['cards'][1]['examples'][2].update(word='lended'), '唯一的目标动词'),
            (lambda d: d['cards'][3].update(photo='missing'), '没有对应照片'),
            (lambda d: d['pairs'][0]['a'].update(en='borrowed a book'), '对照的词形'),
            (lambda d: d['reading']['original'].update(zh='改过的中文'), '教材原句'),
        ]:
            data = json.loads(borrow.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(error=error), self.assertRaisesMessage(ImproperlyConfigured, error):
                borrow.prepare_topic(data)


class BorrowEntryTests(TestCase):
    def test_hub_chapter_home_and_mnemonic_entry(self):
        links = ('href="/english-borrow/"', 'href="/english-bring/"')
        assert_home_contains(self, *links, area='english')
        for route, params in [('grammar', {}), ('grammar', {'chapter': 'basics'}), ('english-mnemonics', {})]:
            with self.subTest(route=route, params=params):
                page = self.client.get(reverse(route), params)
                for link in links:
                    self.assertContains(page, link)
        self.assertContains(self.client.get(reverse('english-mnemonics')), 'id="borrow-lend"', count=1)
