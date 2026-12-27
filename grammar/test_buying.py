import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import buying


class BuyingTests(SimpleTestCase):
    def test_read_only_overview_and_review_targets(self):
        url = reverse('english-buy')
        response = self.client.get(url)
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assertEqual(self.client.head(url).status_code, 200)
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, '五词速查', count=2)
        html = response.content.decode()
        self.assertLess(html.index('id="overview"'), html.index('id="trade"'))
        topic = response.context
        self.assertEqual([(row['word'], row['ipa'], row['pos'], row['past']) for row in topic['overview']], [
            ('buy', 'baɪ', 'v. 动词', 'bought'), ('sell', 'sel', 'v. 动词', 'sold'),
            ('pay', 'peɪ', 'v. 动词', 'paid'), ('cost', 'kɑːst', 'v. 动词', 'cost'),
            ('spend', 'spend', 'v. 动词', 'spent'),
        ])
        for row, card in zip(topic['overview'], topic['words']['cards']):
            self.assertEqual(row['word'], card['word'])
            self.assertIn(row['example'], topic['phrases'])
            self.assertEqual(sum(p['id'] == card['id'] for p in topic['phrases']), 4)
            self.assertContains(response, f'data-sp-say="{row["word"]}"')
            self.assertNotContains(response, f'data-sp-say="{escape(card["wrong"]["bad"])}"')
        self.assertContains(response, 'data-sp-say="bought"')
        self.assertEqual(len(topic['extensions']), 2)
        self.assertContains(response, 'data-sp-quiz="buy-quiz"')
        self.assertContains(response, 'data-sp-question=', count=30)
        for question in topic['quiz']['questions']:
            self.assertContains(response, f'id="{question["target"]}"', count=1)

    def test_all_trades_keep_buyer_seller_and_amount_consistent(self):
        trade = buying.load_topic()['trade']
        self.assertEqual(len(trade['cases']), 18)
        for item, unit, article in [('notebook', 6, 'a'), ('apple', 2, 'an'), ('pencil', 1, 'a')]:
            for count in (1, 2, 3):
                price = unit * count
                amount = buying.NUMBERS[price] + ' yuan'
                name = item + ('s' if count > 1 else '')
                qty = article if count == 1 else buying.NUMBERS[count]
                for buyer, seller in [('Mia', 'Ben'), ('Ben', 'Mia')]:
                    key = f'{item}-{count}-{buyer}'
                    case = trade['cases'][key]
                    with self.subTest(case=key):
                        self.assertEqual((case['buyer'], case['seller'], case['amount']), (buyer, seller, f'{price} 元'))
                        self.assertEqual([line['en'] for line in case['lines']], [
                            f'{buyer} bought {qty} {name} from {seller}.',
                            f'{seller} sold {qty} {name} to {buyer}.',
                            f'{buyer} paid {seller} {amount} for the {name}.',
                            f'The {name} cost {buyer} {amount}.',
                            f'{buyer} spent {amount} on the {name}.',
                        ])
                        for line in case['lines'][2:]:
                            self.assertIn(case['amount'], line['zh'])
                            self.assertIn(buying.PEOPLE[buyer], line['zh'])
        self.assertEqual(trade['initial']['goods'], '一本笔记本')
        self.assertEqual(trade['reverse']['lines'][0]['en'], 'Ben bought a notebook from Mia.')

    def test_listening_goals_have_a_single_solution(self):
        trade = buying.load_topic()['trade']
        self.assertEqual(len(trade['goals']), 3)
        for goal in trade['goals']:
            self.assertEqual([key for key, case in trade['cases'].items()
                              if any(row['en'] == goal['line']['en'] for row in case['lines'])], [goal['case']])

    def test_word_card_dialogues_and_shopping_change(self):
        response = self.client.get(reverse('english-buy'))
        farmer, fair, change = response.context['reading']
        base = buying.DATA_PATH.parent
        for row, unit in [(farmer, '4b-u1'), (fair, '4b-u5')]:
            path = base / 'english-expressions' / f'{unit}.json'
            lines = json.loads(path.read_text(encoding='utf-8'))[row['id']]['dialogue']
            self.assertIn([row['example']['en'], row['example']['zh']], lines)
            self.assertIn('unit=' + unit + '&tab=words#w-', row['link']['url'])
            self.assertContains(response, escape(row['link']['url']))
        source = json.loads((base / 'english-daily-phrases.json').read_text(encoding='utf-8'))
        shopping = next(row for row in source if row['scenario'] == 'u-shopping')
        self.assertIn((change['en'], change['zh']), [(line['en'], line['zh']) for line in shopping['lines']])
        self.assertContains(response, '/phrases/?scenario=u-shopping#phrase-groups')

    def test_every_photo_has_a_credit_and_a_link(self):
        response = self.client.get(reverse('english-buy'))
        photos = response.context['photos']
        self.assertEqual(len(photos), 15)
        for key, photo in photos.items():
            self.assertContains(response, photo['src'])
            self.assertContains(response, f'id="credit-{key}"', count=1)
            self.assertContains(response, f'href="#credit-{key}"')
            for field in ('url', 'license_url'):
                self.assertContains(response, f'href="{escape(photo[field])}"')

    def test_inconsistent_sources_rejected(self):
        for change, message in [
            (lambda d: d['trade']['products'][0].update(price=5), '单价不一致'),
            (lambda d: d['trade']['products'][1].update(price=True), '单价'),
            (lambda d: d['trade']['products'][2].update(article='a'), '冠词'),
            (lambda d: d['trade']['lines']['sell'].update(before='{buyer} '), '人物'),
            (lambda d: d['trade']['lines']['pay'].update(after=' {amount}.'), '金额'),
            (lambda d: d['trade']['lines']['cost'].update(word='costed'), 'cost'),
            (lambda d: d['trade']['tasks'][0].update(case='apple-4-Mia'), '有效交易'),
            (lambda d: d['reading'][0]['example'].update(before='They '), '保留词卡原句'),
            (lambda d: d['reading'][2].update(en='Just ten yuan.'), '找零原句'),
            (lambda d: d['pairs'][1]['b'].update(photo='missing'), '没有对应照片'),
            (lambda d: d['phrases'][0].update(en='sell apples'), '搭配与动词不符'),
        ]:
            data = json.loads(buying.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                buying.prepare_topic(data)


class BuyingEntryTests(TestCase):
    def test_home_hub_chapter_and_mnemonics(self):
        links = ('href="/english-buy/"', 'href="/english-catch/"')
        assert_home_contains(self, *links, area='english')
        for route, params in [('grammar', {}), ('grammar', {'chapter': 'basics'}), ('english-mnemonics', {})]:
            with self.subTest(route=route, params=params):
                page = self.client.get(reverse(route), params)
                for link in links:
                    self.assertContains(page, link)
