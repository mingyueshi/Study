import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import cutting


class CuttingTests(SimpleTestCase):
    def test_read_only_overview_and_review_targets(self):
        url = reverse('english-cut')
        response = self.client.get(url)
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assertEqual(self.client.head(url).status_code, 200)
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, '五词速查', count=2)
        html = response.content.decode()
        self.assertLess(html.index('id="overview"'), html.index('id="board"'))
        topic = response.context
        self.assertEqual([(row['word'], row['ipa'], row['pos'], row['past']) for row in topic['overview']], [
            ('cut', 'kʌt', 'v. 动词', 'cut'), ('slice', 'slaɪs', 'v. 动词', 'sliced'),
            ('chop', 'tʃɑːp', 'v. 动词', 'chopped'), ('dice', 'daɪs', 'v. 动词', 'diced'),
            ('peel', 'piːl', 'v. 动词', 'peeled'),
        ])
        for row, card in zip(topic['overview'], topic['words']['cards']):
            self.assertEqual(row['word'], card['word'])
            self.assertIn(row['example'], topic['phrases'])
            self.assertEqual(sum(p['id'] == card['id'] for p in topic['phrases']), 4)
            self.assertContains(response, f'data-sp-say="{row["word"]}"')
            self.assertNotContains(response, f'data-sp-say="{escape(card["wrong"]["bad"])}"')
        self.assertContains(response, 'data-sp-say="chopped"')
        self.assertEqual(len(topic['extensions']), 2)
        self.assertContains(response, 'data-sp-quiz="cut-quiz"')
        self.assertContains(response, 'data-sp-question=', count=30)
        for question in topic['quiz']['questions']:
            self.assertContains(response, f'id="{question["target"]}"', count=1)

    def test_actions_and_recipe_order(self):
        board = cutting.load_topic()['board']
        self.assertEqual([task['steps'] for task in board['tasks']], [
            ['peel', 'slice'], ['cut', 'dice'], ['peel', 'cut', 'chop'],
        ])
        self.assertCountEqual(board['order'], cutting.WORDS)
        self.assertEqual(board['model']['shapes'], {
            'cut': 'halves', 'slice': 'rounds', 'chop': 'chunks', 'dice': 'cubes', 'peel': 'whole',
        })
        for item in board['actions']:
            self.assertEqual(item['command']['word'].lower(), item['id'])
            self.assertEqual(item['result']['word'], cutting.FORMS[item['id']][2])
        self.assertIn('in half', board['actions'][0]['command']['en'])
        self.assertIn('Roughly', board['actions'][2]['command']['en'])

    def test_recipe_rejects_unreachable_or_wrong_shape_and_skin(self):
        for index, steps, reason in [
            (0, ['peel', 'peel', 'slice'], '无法继续'), (0, ['peel', 'grate'], '有效的备菜指令'),
            (1, ['slice', 'dice'], '无法继续'), (1, ['peel', 'dice'], '成品与要求不符'),
            (2, ['cut', 'peel', 'chop'], '无法继续'), (2, ['peel', 'slice'], '成品与要求不符'),
        ]:
            data = json.loads(cutting.DATA_PATH.read_text(encoding='utf-8'))['board']
            data['tasks'][index]['steps'] = steps
            with self.subTest(steps=steps), self.assertRaisesMessage(ImproperlyConfigured, reason):
                cutting._board(data)

    def test_word_card_links_and_exact_examples(self):
        response = self.client.get(reverse('english-cut'))
        source = cutting.DATA_PATH.with_name('english-data.js').read_text(encoding='utf-8')
        for row in response.context['reading']:
            key, example = row['id'], row['phrase']
            self.assertNotEqual(example['en'], row['example']['en'])
            card = source.split(f"  '{key}': [\n", 1)[1].split('  ],', 1)[0]
            self.assertIn(f"en: '{example['en']}', zh: '{example['zh']}'", card)
            self.assertIn('unit=' + cutting.BOOKS[key][0] + '&tab=words#w-', row['url'])
            self.assertContains(response, escape(row['url']))
            self.assertContains(response, f'data-sp-say="{escape(example["en"])}"')

    def test_every_photo_has_a_credit_and_a_link(self):
        response = self.client.get(reverse('english-cut'))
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
            (lambda d: d['board']['order'].pop(), '覆盖五个动作'),
            (lambda d: d['board']['actions'].pop(), '每个动词需要一个操作'),
            (lambda d: d['board']['actions'][1]['result'].update(word='slices'), '过去式描述结果'),
            (lambda d: d['board']['actions'][2]['command'].update(word='Dice'), '原形发指令'),
            (lambda d: d['board']['tasks'].pop(), '需要三组备菜任务'),
            (lambda d: d['reading'][0]['example'].update(word='give'), '唯一的目标动词'),
            (lambda d: d['reading'][1].update(anchor='bad'), '缺少词卡定位'),
            (lambda d: d['pairs'][1]['b'].update(photo='missing'), '没有对应照片'),
            (lambda d: d['phrases'][0].update(en='slice the bread'), '搭配与动词不符'),
        ]:
            data = json.loads(cutting.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                cutting.prepare_topic(data)


class CuttingEntryTests(TestCase):
    def test_home_hub_chapter_and_mnemonics(self):
        links = ('href="/english-cut/"', 'href="/english-melt/"')
        assert_home_contains(self, *links, area='english')
        for route, params in [('grammar', {}), ('grammar', {'chapter': 'basics'}), ('english-mnemonics', {})]:
            with self.subTest(route=route, params=params):
                page = self.client.get(reverse(route), params)
                for link in links:
                    self.assertContains(page, link)
