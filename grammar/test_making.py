import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import making


class MakingTests(SimpleTestCase):
    def test_read_only_overview_and_review_targets(self):
        url = reverse('english-make')
        response = self.client.get(url)
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assertEqual(self.client.head(url).status_code, 200)
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, '四词速查', count=2)
        html = response.content.decode()
        self.assertLess(html.index('id="overview"'), html.index('id="garden"'))
        topic = response.context
        self.assertEqual([(row['word'], row['ipa'], row['pos'], row['past']) for row in topic['overview']], [
            ('do', 'duː', 'v. 动词', 'did'), ('make', 'meɪk', 'v. 动词', 'made'),
            ('build', 'bɪld', 'v. 动词', 'built'), ('create', 'kriˈeɪt', 'v. 动词', 'created'),
        ])
        for row, card in zip(topic['overview'], topic['words']['cards']):
            self.assertEqual(row['word'], card['word'])
            self.assertIn(row['example'], topic['phrases'])
            self.assertEqual(sum(p['id'] == card['id'] for p in topic['phrases']), 4)
            self.assertContains(response, f'data-sp-say="{row["word"]}"')
            self.assertNotContains(response, f'data-sp-say="{escape(card["wrong"]["bad"])}"')
        self.assertContains(response, 'data-sp-say="built"')
        self.assertEqual(len(topic['extensions']), 2)
        self.assertContains(response, 'data-sp-quiz="make-quiz"')
        self.assertContains(response, 'data-sp-question=', count=24)
        for question in topic['quiz']['questions']:
            self.assertContains(response, f'id="{question["target"]}"', count=1)

    def test_garden_plans_and_narration(self):
        response = self.client.get(reverse('english-make'))
        garden = response.context['garden']
        self.assertEqual(garden['photo']['id'], 'garden')
        self.assertEqual([item['id'] for item in garden['steps']], ['do', 'make', 'build', 'create'])
        for step, past in zip(garden['steps'], ['did', 'made', 'built', 'created']):
            self.assertEqual(step['cue']['word'], step['id'])
            self.assertEqual(step['example']['word'], past)
            for sentence in [step['cue'], step['example']]:
                self.assertContains(response, f'data-sp-say="{escape(sentence["en"])}"')
        self.assertEqual(garden['choices'].count(len(garden['plots'])), 1)
        self.assertEqual(len(garden['plans']), 3)
        for plan in garden['plans']:
            self.assertEqual(len(plan['flowers']), 12)
            self.assertEqual(set(plan['flowers']), {0, 1, 2})
        self.assertContains(response, 'data-plot=', count=12)
        self.assertContains(response, 'data-fence=', count=3)

    def test_original_dialogues_and_unit_links(self):
        response = self.client.get(reverse('english-make'))
        book = making.DATA_PATH.with_name('english-data.js').read_text(encoding='utf-8').replace("\\'", "'")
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
        for term, unit in [('second', '4b-u4'), ('first', '4a-u2'), ('second', '4b-u2'), ('second', '4b-u1')]:
            self.assertContains(response, f'/books/primary-english-{term}/?unit={unit}&amp;tab=texts#dialogue-')

    def test_every_photo_has_a_credit_and_a_link(self):
        response = self.client.get(reverse('english-make'))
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
            (lambda d: d['garden']['steps'].reverse(), '花园步骤'),
            (lambda d: d['garden']['steps'][0]['example'].update(word='doing'), '原形和过去式'),
            (lambda d: d['garden']['steps'][1].pop('prompt'), '活动说明'),
            (lambda d: d['garden']['plans'][2]['flowers'].pop(), '花位数量'),
            (lambda d: d['garden']['plans'][2].update(flowers=d['garden']['plans'][0]['flowers']), '方案不能重复'),
            (lambda d: d['reading'][0]['lines'][0].update(word='make'), '词形或说话人'),
            (lambda d: d['reading'][1].update(id='4b-u2-d2'), '课文编号'),
            (lambda d: d['reading'][2].pop('anchor'), '课文定位'),
            (lambda d: d['reading'][3]['lines'][0].update(after=' now?'), '双 do 问句'),
            (lambda d: d['phrases'][0].update(en='make a cake'), '搭配与动词不符'),
        ]:
            data = json.loads(making.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                making.prepare_topic(data)


class MakingEntryTests(TestCase):
    def test_home_hub_chapter_and_mnemonics(self):
        links = ('href="/english-make/"', 'href="/english-learn/"')
        assert_home_contains(self, *links, area='english')
        for route, params in [('grammar', {}), ('grammar', {'chapter': 'basics'}), ('english-mnemonics', {})]:
            with self.subTest(route=route, params=params):
                page = self.client.get(reverse(route), params)
                for link in links:
                    self.assertContains(page, link)
