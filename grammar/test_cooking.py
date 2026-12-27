import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import cooking


class CookingTests(SimpleTestCase):
    def test_read_only_overview_and_review_targets(self):
        url = reverse('english-cook')
        response = self.client.get(url)
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assertEqual(self.client.head(url).status_code, 200)
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, '五词速查', count=2)
        html = response.content.decode()
        self.assertLess(html.index('id="overview"'), html.index('id="kitchen"'))
        topic = response.context
        self.assertEqual([(row['word'], row['ipa'], row['pos'], row['past']) for row in topic['overview']], [
            ('cook', 'kʊk', 'v. 动词\nn. 名词', 'cooked'), ('boil', 'bɔɪl', 'v. 动词', 'boiled'),
            ('steam', 'stiːm', 'v. 动词\nn. 名词', 'steamed'), ('fry', 'fraɪ', 'v. 动词', 'fried'),
            ('bake', 'beɪk', 'v. 动词', 'baked'),
        ])
        for row, card in zip(topic['overview'], topic['words']['cards']):
            self.assertEqual(row['word'], card['word'])
            self.assertIn(row['example'], topic['phrases'])
            self.assertEqual(sum(p['id'] == card['id'] for p in topic['phrases']), 4)
            self.assertContains(response, f'data-sp-say="{row["word"]}"')
            self.assertNotContains(response, f'data-sp-say="{escape(card["wrong"]["bad"])}"')
        self.assertContains(response, 'data-sp-say="fried"')
        self.assertEqual(len(topic['extensions']), 2)
        self.assertContains(response, 'data-sp-quiz="cook-quiz"')
        self.assertContains(response, 'data-sp-question=', count=30)
        for question in topic['quiz']['questions']:
            self.assertContains(response, f'id="{question["target"]}"', count=1)

    def test_kitchen_uses_same_food_in_five_sentences(self):
        response = self.client.get(reverse('english-cook'))
        kitchen = response.context['kitchen']
        self.assertEqual(kitchen['general']['word'], 'cook')
        self.assertEqual([row['word'] for row in kitchen['methods']], ['boil', 'steam', 'fry', 'bake'])
        self.assertContains(response, 'class="cook-figure"', count=4)
        for row in kitchen['items']:
            word = row['word']
            self.assertEqual(row['example']['en'], f'I {word} potatoes.')
            self.assertContains(response, f'data-kitchen-pick="{word}"', count=1)
            self.assertContains(response, f'data-kitchen-answer="{word}"', count=1)
            self.assertContains(response, f'data-sp-say="I {word} potatoes."')
            self.assertContains(response, row['clue'])

    def test_original_songs_and_added_phrase_belong_to_correct_units(self):
        response = self.client.get(reverse('english-cook'))
        book = cooking.DATA_PATH.with_name('english-data.js').read_text(encoding='utf-8').replace("\\'", "'")
        job, skill, card = response.context['reading']
        for scene in (job, skill):
            story = book.split(f"id: '{scene['id']}'", 1)[1].split('    lines: [', 1)[1].split('    ],', 1)[0]
            line = scene['example']
            self.assertIn(f"en: '{line['en']}', zh: '{line['zh']}'", story)
            self.assertIn('unit=' + scene['id'][:5] + '&tab=texts#dialogue-', scene['url'])
            self.assertContains(response, escape(scene['url']))
            self.assertContains(response, f'data-sp-say="{escape(line["en"])}"')
        path = cooking.DATA_PATH.parent / 'english-expressions' / '4b-u1.json'
        phrases = json.loads(path.read_text(encoding='utf-8'))['bake']['phrases']
        self.assertIn([card['example']['en'], card['example']['zh']], phrases)
        self.assertIn('unit=4b-u1&tab=words#w-', card['url'])
        self.assertContains(response, escape(card['url']))

    def test_every_photo_has_a_credit_and_a_link(self):
        response = self.client.get(reverse('english-cook'))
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
            (lambda d: d['kitchen']['items'].reverse(), '总称和四种做法'),
            (lambda d: d['kitchen']['items'][2].pop('hint'), '提示不完整'),
            (lambda d: d['kitchen'].pop('intro'), '需要引导'),
            (lambda d: d['reading'][0]['example'].update(before='I can '), '保留教材原文'),
            (lambda d: d['reading'][1].update(id='4b-u2-d1'), '两首歌谣'),
            (lambda d: d['reading'][2].update(anchor='dialogue-x'), '原文定位'),
            (lambda d: d['pairs'][1]['b'].update(photo='missing'), '没有对应照片'),
            (lambda d: d['phrases'][0].update(en='bake bread'), '搭配与动词不符'),
        ]:
            data = json.loads(cooking.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                cooking.prepare_topic(data)


class CookingEntryTests(TestCase):
    def test_home_hub_chapter_and_mnemonics(self):
        links = ('href="/english-cook/"', 'href="/english-directions/"')
        assert_home_contains(self, *links, area='english')
        for route, params in [('grammar', {}), ('grammar', {'chapter': 'basics'}), ('english-mnemonics', {})]:
            with self.subTest(route=route, params=params):
                page = self.client.get(reverse(route), params)
                for link in links:
                    self.assertContains(page, link)
