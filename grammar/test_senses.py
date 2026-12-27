import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import senses


class SensesTests(SimpleTestCase):
    def test_read_only_five_word_page(self):
        url = reverse('english-senses')
        response = self.client.get(url)
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assertEqual(self.client.head(url).status_code, 200)
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, '五词速查', count=2)
        self.assertNotContains(response, '四词速查')
        self.assertNotContains(response, '四个词的用法')
        html = response.content.decode()
        self.assertLess(html.index('id="overview"'), html.index('id="observe"'))
        topic = response.context
        self.assertEqual([(row['word'], row['ipa'], row['past']) for row in topic['overview']], [
            ('look', 'lʊk', 'looked'), ('sound', 'saʊnd', 'sounded'), ('smell', 'smel', 'smelled'),
            ('taste', 'teɪst', 'tasted'), ('feel', 'fiːl', 'felt'),
        ])
        for row, card in zip(topic['overview'], topic['words']['cards']):
            self.assertEqual(row['pos'], '系动词')
            self.assertEqual(row['word'], card['word'])
            self.assertIn(row['example'], topic['phrases'])
            self.assertEqual(sum(p['id'] == card['id'] for p in topic['phrases']), 4)
            self.assertNotContains(response, f'data-sp-say="{escape(card["wrong"]["bad"])}"')
        self.assertEqual(len(topic['extensions']), 2)
        self.assertContains(response, 'data-sp-quiz="senses-quiz"')
        self.assertContains(response, 'data-sp-question=', count=30)
        for question in topic['quiz']['questions']:
            self.assertContains(response, f'id="{question["target"]}"', count=1)

    def test_observation_covers_every_sense_for_both_objects(self):
        response = self.client.get(reverse('english-senses'))
        self.assertContains(response, 'data-sense-answer', count=10)
        self.assertContains(response, 'data-sense-pick=', count=50)
        scenes = response.context['scenes']
        self.assertEqual([scene['id'] for scene in scenes], ['apple', 'bread'])
        for scene in scenes:
            self.assertEqual(scene['photo']['id'], scene['id'])
            examples = [step['example'] for step in scene['steps']]
            self.assertEqual(examples[0]['family'], 'look')
            self.assertCountEqual([ex['word'] for ex in examples], ['looks', 'sounds', 'smells', 'tastes', 'feels'])
            for example in examples:
                self.assertContains(response, f'data-sp-say="{escape(example["en"])}"')

    def test_book_excerpts_and_science_activity(self):
        response = self.client.get(reverse('english-senses'))
        book = senses.DATA_PATH.with_name('english-data.js').read_text(encoding='utf-8').replace("\\'", "'")
        for reading in response.context['reading']:
            story = book.split(f"id: '{reading['id']}'", 1)[1].split('    lines: [', 1)[1].split('    ],', 1)[0]
            example = reading['example']
            original = f"en: '{example['en']}', zh: '{example['zh']}'"
            self.assertIn(original, story)
            self.assertIn(f"who: '{reading['speaker']}'", next(line for line in story.splitlines() if original in line))
        self.assertContains(response, '/books/primary-english-first/?unit=4a-u3&amp;tab=texts')
        self.assertContains(response, '/books/primary-english-second/?unit=4b-u2&amp;tab=texts')
        self.assertContains(response, 'href="/science/lab/#lesson-su4-5"', count=2)

    def test_every_photo_has_a_credit_and_a_link(self):
        response = self.client.get(reverse('english-senses'))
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
            (lambda d: d['scenes'][0]['steps'].pop(), '每种感官各一次'),
            (lambda d: d['scenes'][1]['steps'][2].update(word='sound'), '第三人称单数'),
            (lambda d: d['scenes'][0]['steps'][0].pop('clue'), '缺少感官线索'),
            (lambda d: d['cards'][0].pop('hint'), '误选提示'),
            (lambda d: d['cards'].pop(), '一一对应'),
            (lambda d: d['reading'][0].update(word='tastes'), '课文词形'),
            (lambda d: d['reading'][1].update(id='4a-u2-d2'), '原始编号'),
            (lambda d: d['links'][0].update(anchor='lesson-su4-4'), '声音实验链接'),
        ]:
            data = json.loads(senses.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                senses.prepare_topic(data)


class SensesEntryTests(TestCase):
    def test_home_hub_chapters_and_mnemonics(self):
        assert_home_contains(self, 'href="/english-senses/"', 'href="/english-wear/"', area='english')
        for route, params in [('grammar', {}), ('grammar', {'chapter': 'basics'}),
                              ('grammar', {'chapter': 'adjectives'}), ('english-mnemonics', {})]:
            with self.subTest(route=route, params=params):
                page = self.client.get(reverse(route), params)
                self.assertContains(page, 'href="/english-senses/"')
                if params.get('chapter') != 'adjectives':
                    self.assertContains(page, 'href="/english-wear/"')
