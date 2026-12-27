import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import learn


class LearnTests(SimpleTestCase):
    def test_read_only_overview_and_review_targets(self):
        url = reverse('english-learn')
        response = self.client.get(url)
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assertEqual(self.client.head(url).status_code, 200)
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, '四词速查', count=2)
        html = response.content.decode()
        self.assertLess(html.index('id="overview"'), html.index('id="keys"'))
        topic = response.context
        self.assertEqual([(row['word'], row['ipa'], row['pos'], row['past']) for row in topic['overview']], [
            ('learn', 'lɝːn', 'v. 动词', 'learned'), ('study', 'ˈstʌd.i', 'v. 动词', 'studied'),
            ('teach', 'tiːtʃ', 'v. 动词', 'taught'), ('practice', 'ˈpræk.tɪs', 'v. 动词', 'practiced'),
        ])
        for row, card in zip(topic['overview'], topic['words']['cards']):
            self.assertEqual(row['word'], card['word'])
            self.assertIn(row['example'], topic['phrases'])
            self.assertEqual(sum(p['id'] == card['id'] for p in topic['phrases']), 4)
            self.assertContains(response, f'data-sp-say="{row["word"]}"')
            self.assertNotContains(response, f'data-sp-say="{escape(card["wrong"]["bad"])}"')
        self.assertContains(response, 'data-sp-say="practiced"')
        self.assertEqual(len(topic['extensions']), 2)
        self.assertContains(response, 'data-sp-quiz="learn-quiz"')
        self.assertContains(response, 'data-sp-question=', count=24)
        for question in topic['quiz']['questions']:
            self.assertContains(response, f'id="{question["target"]}"', count=1)

    def test_piano_groupings_and_transfer_to_a_new_range(self):
        response = self.client.get(reverse('english-learn'))
        keys = response.context['keys']
        self.assertEqual(keys['photo']['id'], 'piano')
        self.assertContains(response, 'data-sp-say="I&#x27;m studying the pattern of the black keys."')
        self.assertEqual([item['id'] for item in keys['steps']], ['study', 'teach', 'practice', 'learn'])
        for step, blacks, targets in zip(keys['steps'], [[], [2, 3], [3, 2], [2, 3, 2]], [[], [1], [5], [2, 9]]):
            notes = step['notes']
            pattern = ''.join('#' if note['black'] else ' ' for note in notes)
            self.assertEqual([len(group) for group in pattern.split()], blacks)
            self.assertEqual([i for i, note in enumerate(notes, 1) if note['name'] == 'C'], targets)
            self.assertEqual(step['example']['family'], step['id'])
            self.assertContains(response, f'data-sp-say="{escape(step["example"]["en"])}"')
        self.assertContains(response, 'data-note="C"', count=3)
        self.assertContains(response, 'id="keys-teach"', count=1)

    def test_original_dialogues_and_unit_links(self):
        response = self.client.get(reverse('english-learn'))
        book = learn.DATA_PATH.with_name('english-data.js').read_text(encoding='utf-8').replace("\\'", "'")
        for reading in response.context['reading']:
            story = book.split(f"id: '{reading['id']}'", 1)[1].split('    lines: [', 1)[1].split('    ],', 1)[0]
            example = reading['example']
            original = f"en: '{example['en']}', zh: '{example['zh']}'"
            self.assertIn(original, story)
            self.assertIn(f"who: '{reading['speaker']}'", next(line for line in story.splitlines() if original in line))
            self.assertIn('#' + reading['anchor'], reading['url'])
            self.assertContains(response, escape(reading['url']))
        for term, unit in [('first', '4a-u1'), ('second', '4b-u3'), ('second', '4b-u5')]:
            self.assertContains(response, f'/books/primary-english-{term}/?unit={unit}&amp;tab=texts#dialogue-')
        words = book.split("id: '4b-u2',", 1)[1].split("id: '4b-u3',", 1)[0]
        self.assertIn("w('practise',", words)
        self.assertContains(response, '/books/primary-english-second/?unit=4b-u2&amp;tab=words#w-')
        self.assertContains(response, 'We practice this song during choir practice.')
        self.assertContains(response, 'We practise this song during choir practice.')

    def test_every_photo_has_a_credit_and_a_link(self):
        response = self.client.get(reverse('english-learn'))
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
            (lambda d: d['keys'].reverse(), '观察、示范、练习和检验'),
            (lambda d: d['keys'][0]['example'].update(word='learned'), '琴键提示或动词不符'),
            (lambda d: d['keys'][0]['present'].update(after=' music.'), '同一件事的两种时态'),
            (lambda d: d['keys'][1].pop('prompt'), '琴键提示或动词不符'),
            (lambda d: d['reading'][0].update(word='study'), '词形、说话人'),
            (lambda d: d['reading'][1].update(id='4b-u2-d2'), '课文编号'),
            (lambda d: d['reading'][2].pop('anchor'), '课文定位不全'),
            (lambda d: d['spelling'].update(text='practice'), '教材的英美拼写'),
            (lambda d: d['phrases'][0].update(en='study hard'), '搭配与动词不符'),
        ]:
            data = json.loads(learn.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                learn.prepare_topic(data)


class LearnEntryTests(TestCase):
    def test_home_hub_chapter_and_mnemonics(self):
        links = ('href="/english-learn/"', 'href="/english-find/"')
        assert_home_contains(self, *links, area='english')
        for route, params in [('grammar', {}), ('grammar', {'chapter': 'basics'}), ('english-mnemonics', {})]:
            with self.subTest(route=route, params=params):
                page = self.client.get(reverse(route), params)
                for link in links:
                    self.assertContains(page, link)
