import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import growing


class GrowingTests(SimpleTestCase):
    def test_read_only_overview_and_review_targets(self):
        url = reverse('english-grow')
        response = self.client.get(url)
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assertEqual(self.client.head(url).status_code, 200)
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, '四词速查', count=2)
        html = response.content.decode()
        self.assertLess(html.index('id="overview"'), html.index('id="crop"'))
        topic = response.context
        self.assertEqual([(row['word'], row['ipa'], row['pos'], row['past']) for row in topic['overview']], [
            ('plant', 'plænt', 'v. 动词', 'planted'), ('grow', 'ɡroʊ', 'v. 动词', 'grew'),
            ('pick', 'pɪk', 'v. 动词', 'picked'), ('harvest', 'ˈhɑːr.vəst', 'v. 动词', 'harvested'),
        ])
        for row, card in zip(topic['overview'], topic['words']['cards']):
            self.assertEqual(row['word'], card['word'])
            self.assertIn(row['example'], topic['phrases'])
            self.assertEqual(sum(p['id'] == card['id'] for p in topic['phrases']), 4)
            self.assertContains(response, f'data-sp-say="{row["word"]}"')
            self.assertNotContains(response, f'data-sp-say="{escape(card["wrong"]["bad"])}"')
        self.assertContains(response, 'data-sp-say="picked"')
        self.assertEqual(len(topic['extensions']), 2)
        self.assertContains(response, 'data-sp-quiz="grow-quiz"')
        self.assertContains(response, 'data-sp-question=', count=24)
        for question in topic['quiz']['questions']:
            self.assertContains(response, f'id="{question["target"]}"', count=1)

    def test_two_pickings_and_harvest(self):
        response = self.client.get(reverse('english-grow'))
        crop = response.context['crop']
        self.assertEqual(crop['counts'], [3, 2, 5])
        self.assertEqual([crop['rounds'].count(i) for i in (1, 2)], [3, 2])
        self.assertContains(response, 'data-tomato=', count=5)
        steps = crop['steps']
        self.assertEqual([s['choices'] for s in steps], [
            ['planted', 'harvested'], ['planted', 'grew'], [], [], ['two', 'three', 'five'],
        ])
        self.assertEqual([s['example']['word'] for s in steps], ['planted', 'grew', 'picked', 'picked', 'harvested'])
        self.assertEqual(steps[3]['example']['en'], 'We picked two more tomatoes.')
        self.assertEqual(steps[4]['answer'], 'five')
        for step in steps:
            en = step['example']['en']
            self.assertEqual(step['before'] + step['answer'] + step['after'], en)
            self.assertContains(response, f'data-sp-say="{escape(en)}"')

    def test_original_dialogues_and_unit_links(self):
        response = self.client.get(reverse('english-grow'))
        book = growing.DATA_PATH.with_name('english-data.js').read_text(encoding='utf-8').replace("\\'", "'")
        for reading in response.context['reading']:
            story = book.split(f"id: '{reading['id']}'", 1)[1].split('    lines: [', 1)[1].split('    ],', 1)[0]
            for example in reading['lines']:
                original = f"en: '{example['en']}', zh: '{example['zh']}'"
                self.assertIn(original, story)
                source = next(line for line in story.splitlines() if original in line)
                self.assertIn(f"who: '{example['speaker']}'", source)
                self.assertContains(response, f'data-sp-say="{escape(example["en"])}"')
            self.assertIn('#' + reading['anchor'], reading['url'])
            self.assertContains(response, escape(reading['url']))
        for unit, count in [('4b-u4', 3), ('4b-u6', 1)]:
            self.assertContains(response, f'/books/primary-english-second/?unit={unit}&amp;tab=texts#dialogue-',
                                count=count)

    def test_every_photo_has_a_credit_and_a_link(self):
        response = self.client.get(reverse('english-grow'))
        photos = response.context['photos']
        self.assertEqual(len(photos), 12)
        for key, photo in photos.items():
            self.assertContains(response, photo['src'])
            self.assertContains(response, f'id="credit-{key}"', count=1)
            self.assertContains(response, f'href="#credit-{key}"')
            for field in ('url', 'license_url'):
                self.assertContains(response, f'href="{escape(photo[field])}"')

    def test_inconsistent_sources_rejected(self):
        for change, message in [
            (lambda d: d['crop']['steps'].reverse(), '五个阶段'),
            (lambda d: d['crop']['steps'][0].pop('hint'), '干扰项或提示'),
            (lambda d: d['crop']['steps'][1].update(wrong='grows'), '干扰项或提示'),
            (lambda d: d['crop']['steps'][2]['example'].update(after=' two tomatoes.'), '数量和采摘图不符'),
            (lambda d: d['crop']['steps'][3]['example'].update(after=' three more tomatoes.'), '数量和采摘图不符'),
            (lambda d: d['crop']['steps'][4]['example'].update(zh='总共 6 个。'), '数量和采摘图不符'),
            (lambda d: d['reading'][0]['lines'][0].update(word='plant'), '说话人或重点词'),
            (lambda d: d['reading'][1].update(id='4b-u2-d2'), '课文编号'),
            (lambda d: d['reading'][2]['lines'][0].update(after=' rice.'), '水稻原句'),
            (lambda d: d['reading'][3].pop('anchor'), '原文定位'),
            (lambda d: d['phrases'][0].update(en='grow rice'), '搭配与动词不符'),
        ]:
            data = json.loads(growing.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                growing.prepare_topic(data)


class GrowingEntryTests(TestCase):
    def test_home_hub_chapter_and_mnemonics(self):
        links = ('href="/english-grow/"', 'href="/english-win/"')
        assert_home_contains(self, *links, area='english')
        for route, params in [('grammar', {}), ('grammar', {'chapter': 'basics'}), ('english-mnemonics', {})]:
            with self.subTest(route=route, params=params):
                page = self.client.get(reverse(route), params)
                for link in links:
                    self.assertContains(page, link)
