import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import pouring


class PouringTests(SimpleTestCase):
    def test_read_only_overview_and_review_targets(self):
        url = reverse('english-pour')
        response = self.client.get(url)
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assertEqual(self.client.head(url).status_code, 200)
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, '五词速查', count=2)
        html = response.content.decode()
        self.assertLess(html.index('id="overview"'), html.index('id="lab"'))
        topic = response.context
        self.assertEqual([(row['word'], row['ipa'], row['pos'], row['past']) for row in topic['overview']], [
            ('pour', 'pɔːr', 'v. 动词', 'poured'), ('fill', 'fɪl', 'v. 动词', 'filled'),
            ('spill', 'spɪl', 'v. 动词', 'spilled'), ('empty', 'ˈemp.ti', 'v. 动词', 'emptied'),
            ('flow', 'floʊ', 'v. 动词', 'flowed'),
        ])
        for row, card in zip(topic['overview'], topic['words']['cards']):
            self.assertEqual(row['word'], card['word'])
            self.assertIn(row['example'], topic['phrases'])
            self.assertEqual(sum(p['id'] == card['id'] for p in topic['phrases']), 4)
            self.assertContains(response, f'data-sp-say="{row["word"]}"')
            self.assertNotContains(response, f'data-sp-say="{escape(card["wrong"]["bad"])}"')
        self.assertContains(response, 'data-sp-say="emptied"')
        self.assertEqual(len(topic['extensions']), 2)
        self.assertContains(response, 'data-sp-quiz="pour-quiz"')
        self.assertContains(response, 'data-sp-question=', count=30)
        for question in topic['quiz']['questions']:
            self.assertContains(response, f'id="{question["target"]}"', count=1)

    def test_lab_commands_and_effects(self):
        lab = pouring.load_topic()['lab']
        self.assertEqual((lab['jug'], lab['glass']), (600, 300))
        self.assertEqual([[step['action'] for step in task['steps']] for task in lab['tasks']],
                         [['100', 'empty'], ['200', '100'], ['100', '200', '100']])
        self.assertEqual(lab['tasks'][1]['steps'][-1]['en'], 'Fill the glass to the brim.')
        for key, expected in [('partial', 'flow'), ('brim', 'fill'), ('over', 'spill'), ('empty', 'empty')]:
            self.assertEqual(lab['reports'][key]['family'], expected)
        self.assertEqual(lab['reports']['over']['en'], 'Water spilled over the rim.')

    def test_lab_rejects_unreachable_or_mismatched_tasks(self):
        for index, steps, reason in [
            (0, ['empty'], '杯里没水'), (0, ['100', 'drain'], '未知量杯指令'),
            (1, ['fill'], '无法一步'), (1, ['200', '200'], '与目标不符'),
            (2, ['200', 'empty', '200', 'empty', '200', '100'], '无法一步'),
        ]:
            data = json.loads(pouring.DATA_PATH.read_text(encoding='utf-8'))['lab']
            data['tasks'][index]['steps'] = steps
            with self.subTest(steps=steps), self.assertRaisesMessage(ImproperlyConfigured, reason):
                pouring._lab(data)

    def test_word_card_links_and_exact_examples(self):
        response = self.client.get(reverse('english-pour'))
        source = pouring.DATA_PATH.with_name('english-data.js').read_text(encoding='utf-8')
        for row in response.context['reading']:
            key, example = row['id'], row['phrase']
            self.assertNotEqual(example['en'], row['example']['en'])
            card = source.split(f"  '{key}': [\n", 1)[1].split('  ],', 1)[0]
            self.assertIn(f"en: '{example['en']}', zh: '{example['zh']}'", card)
            self.assertIn('unit=' + pouring.BOOKS[key][0] + '&tab=words#w-', row['url'])
            self.assertContains(response, escape(row['url']))
            self.assertContains(response, f'data-sp-say="{escape(example["en"])}"')

    def test_every_photo_has_a_credit_and_a_link(self):
        response = self.client.get(reverse('english-pour'))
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
            (lambda d: d['lab']['reports'].pop('over'), '缺少水量变化例句'),
            (lambda d: d['lab']['reports']['brim'].update(word='poured'), '动作或提示不符'),
            (lambda d: d['lab']['tasks'].pop(), '三组量杯指令'),
            (lambda d: d['reading'][0]['example'].update(word='give'), '唯一的目标动词'),
            (lambda d: d['reading'][1].update(anchor='bad'), '缺少词卡定位'),
            (lambda d: d['pairs'][1]['b'].update(photo='missing'), '没有对应照片'),
            (lambda d: d['phrases'][0].update(en='fill the glass'), '搭配与动词不符'),
        ]:
            data = json.loads(pouring.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                pouring.prepare_topic(data)


class PouringEntryTests(TestCase):
    def test_home_hub_chapter_and_mnemonics(self):
        links = ('href="/english-pour/"', 'href="/english-open/"')
        assert_home_contains(self, *links, area='english')
        for route, params in [('grammar', {}), ('grammar', {'chapter': 'basics'}), ('english-mnemonics', {})]:
            with self.subTest(route=route, params=params):
                page = self.client.get(reverse(route), params)
                for link in links:
                    self.assertContains(page, link)
