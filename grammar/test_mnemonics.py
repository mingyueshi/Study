import json

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from config.test_helpers import assert_home_contains
from . import mnemonics


class MnemonicsContentTests(SimpleTestCase):
    def test_topic_renders_all_examples_and_exercises(self):
        url = reverse('english-mnemonics')
        response = self.client.get(url)
        self.assertContains(response, '英语口诀')
        self.assertContains(response, 'data-sidebar-layout=".mnemonic-sidebar"')
        self.assertEqual(len(response.context['groups']), 5)
        self.assertEqual(response.context['card_total'], 24)
        self.assertContains(response, 'data-mnemonic-question', count=24)
        self.assertContains(response, 'aria-label="两组例子对照"', count=24)
        self.assertContains(response, 'data-mnemonic-say=', count=121)
        self.assertContains(response, 'data-mnemonic-say="jumped"', count=2)
        for group in response.context['groups']:
            for card in group['cards']:
                with self.subTest(card=card['id']):
                    self.assertContains(response, f'id="{card["id"]}"', count=1)
        self.assertEqual(self.client.post(url).status_code, 405)

    def test_content_validation_rejects_incomplete_examples_and_wrong_answers(self):
        data = json.loads(mnemonics.DATA_PATH.read_text(encoding='utf-8'))
        card = data['groups'][0]['cards'][0]
        pair = card['pairs'].pop()
        with self.assertRaisesMessage(ImproperlyConfigured, '需要两组完整的中英对照'):
            mnemonics.prepare_topic(data)
        card['pairs'].append(pair)
        card['quiz']['answer'] = 'none'
        with self.assertRaisesMessage(ImproperlyConfigured, '选项或答案无效'):
            mnemonics.prepare_topic(data)


class MnemonicsEntryTests(TestCase):
    def test_topic_is_linked_from_english_and_grammar(self):
        link = f'href="{reverse("english-mnemonics")}"'
        assert_home_contains(self, link, area='english')
        self.assertContains(self.client.get(reverse('grammar')), link, count=1)
