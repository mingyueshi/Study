import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import melting


class MeltingTests(SimpleTestCase):
    def test_read_only_overview_and_review_targets(self):
        url = reverse('english-melt')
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
            ('melt', 'melt', 'v. 动词', 'melted'), ('freeze', 'friːz', 'v. 动词', 'froze'),
            ('dissolve', 'dɪˈzɑːlv', 'v. 动词', 'dissolved'), ('evaporate', 'ɪˈvæp.ə.reɪt', 'v. 动词', 'evaporated'),
            ('condense', 'kənˈdens', 'v. 动词', 'condensed'),
        ])
        for row, card in zip(topic['overview'], topic['words']['cards']):
            self.assertEqual(row['word'], card['word'])
            self.assertIn(row['example'], topic['phrases'])
            self.assertEqual(sum(p['id'] == card['id'] for p in topic['phrases']), 4)
            self.assertContains(response, f'data-sp-say="{row["word"]}"')
            self.assertNotContains(response, f'data-sp-say="{escape(card["wrong"]["bad"])}"')
        self.assertContains(response, 'data-sp-say="froze"')
        self.assertEqual(len(topic['extensions']), 2)
        self.assertContains(response, 'data-sp-quiz="melt-quiz"')
        self.assertContains(response, 'data-sp-question=', count=30)
        for question in topic['quiz']['questions']:
            self.assertContains(response, f'id="{question["target"]}"', count=1)

    def test_lab_commands_and_effects(self):
        lab = melting.load_topic()['lab']
        self.assertEqual([task['steps'] for task in lab['tasks']], [
            ['melt', 'freeze'], ['melt', 'dissolve', 'evaporate', 'condense'], ['evaporate', 'condense'],
        ])
        for verb, transitions in lab['model']['moves'].items():
            for target in transitions.values():
                self.assertEqual(lab['states'][target]['command']['word'].lower(), verb)
                self.assertEqual(lab['states'][target]['result']['word'], melting.FORMS[verb][2])
        self.assertEqual(lab['states']['ice']['result']['en'], 'The water froze.')
        for before, after, dish in [('water', 'dew', 'dry'), ('brine', 'salt-dew', 'crystals')]:
            dry = lab['model']['moves']['evaporate'][before]
            self.assertFalse(lab['states'][dry]['wet'])
            self.assertEqual(lab['model']['moves']['condense'][dry], after)
            self.assertTrue(lab['states'][after]['wet'])
            self.assertEqual(lab['states'][dry]['dish'], dish)
            self.assertEqual(lab['states'][after]['dish'], dish)

    def test_lab_rejects_unreachable_or_mismatched_tasks(self):
        for index, steps, reason in [
            (0, ['freeze'], '无法执行'), (0, ['melt', 'boil'], '未知动作'),
            (1, ['melt', 'evaporate', 'condense'], '和任务不符'),
            (2, ['condense'], '无法执行'),
        ]:
            data = json.loads(melting.DATA_PATH.read_text(encoding='utf-8'))['lab']
            data['tasks'][index]['steps'] = steps
            with self.subTest(steps=steps), self.assertRaisesMessage(ImproperlyConfigured, reason):
                melting._lab(data)

    def test_word_card_links_and_exact_examples(self):
        response = self.client.get(reverse('english-melt'))
        source = melting.DATA_PATH.with_name('english-data.js').read_text(encoding='utf-8')
        for row in response.context['reading']:
            key, example = row['id'], row['phrase']
            self.assertNotEqual(example['en'], row['example']['en'])
            card = source.split(f"  '{key}': [\n", 1)[1].split('  ],', 1)[0]
            self.assertIn(f"en: '{example['en']}', zh: '{example['zh']}'", card)
            self.assertIn('unit=' + melting.BOOKS[key][0] + '&tab=words#w-', row['url'])
            self.assertContains(response, escape(row['url']))
            self.assertContains(response, f'data-sp-say="{escape(example["en"])}"')

    def test_every_photo_has_a_credit_and_a_link(self):
        response = self.client.get(reverse('english-melt'))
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
            (lambda d: d['lab']['predictions'].pop(), '需要两种不同的预测'),
            (lambda d: d['lab']['observations'].pop('crystals'), '缺少实验现象'),
            (lambda d: d['lab']['observations']['ice']['result'].update(word='freezes'), '过去式描述变化'),
            (lambda d: d['lab']['actions']['melt']['command'].update(word='Freeze'), '指令需要对应'),
            (lambda d: d['lab']['tasks'].pop(), '需要三组听指令任务'),
            (lambda d: d['reading'][0]['example'].update(word='give'), '唯一的目标动词'),
            (lambda d: d['reading'][1].update(anchor='bad'), '缺少词卡定位'),
            (lambda d: d['pairs'][1]['b'].update(photo='missing'), '没有对应照片'),
            (lambda d: d['phrases'][0].update(en='freeze the water'), '搭配与动词不符'),
        ]:
            data = json.loads(melting.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                melting.prepare_topic(data)


class MeltingEntryTests(TestCase):
    def test_home_hub_chapter_and_mnemonics(self):
        links = ('href="/english-melt/"', 'href="/english-rise/"')
        assert_home_contains(self, *links, area='english')
        for route, params in [('grammar', {}), ('grammar', {'chapter': 'basics'}), ('english-mnemonics', {})]:
            with self.subTest(route=route, params=params):
                page = self.client.get(reverse(route), params)
                for link in links:
                    self.assertContains(page, link)
