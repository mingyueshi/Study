import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import wear


class WearTopicTests(SimpleTestCase):
    def test_overview_and_audio_use_actual_words_not_anchor_ids(self):
        url = reverse('english-wear')
        response = self.client.get(url)
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assertEqual(self.client.head(url).status_code, 200)
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, 'data-sidebar-layout=".sp-sidebar"')
        html = response.content.decode()
        self.assertLess(html.index('id="overview"'), html.index('id="stages"'))
        topic = response.context
        self.assertEqual([(row['word'], row['ipa'], row['past'], row['pos']) for row in topic['overview']], [
            ('put on', 'pʊt ɑːn', 'put on', '短语动词'), ('wear', 'wer', 'wore', 'v. 动词'),
            ('take off', 'teɪk ɑːf', 'took off', '短语动词'), ('dress', 'dres', 'dressed', 'v. 动词'),
        ])
        for row, card in zip(topic['overview'], topic['words']['cards']):
            self.assertEqual(row['word'], card['word'])
            self.assertEqual(row['id'], card['id'])
            self.assertIn(row['example'], topic['phrases'])
            self.assertContains(response, f'id="word-{row["id"]}"', count=1)
            self.assertContains(response, f'data-sp-say="{row["word"]}"')
            self.assertNotContains(response, f'data-sp-say="{escape(card["wrong"]["bad"])}"')
            if '-' in row['id']:
                self.assertNotContains(response, f'data-sp-say="{row["id"]}"')
        self.assertEqual(len(topic['phrases']), 16)
        self.assertEqual(len(topic['extensions']), 2)
        self.assertContains(response, 'data-sp-quiz="wear-quiz"')
        self.assertContains(response, 'data-sp-question=', count=24)
        for question in topic['quiz']['questions']:
            self.assertContains(response, f'id="{question["target"]}"', count=1)

    def test_three_moments_have_the_same_subject_tense_and_object(self):
        response = self.client.get(reverse('english-wear'))
        self.assertContains(response, 'data-wear-answer', count=9)
        self.assertContains(response, 'data-wear-pick=', count=27)
        for scene in response.context['stages']:
            self.assertEqual(scene['photo']['id'], scene['id'])
            self.assertEqual([step['example']['en'] for step in scene['steps']], [
                f'{scene["subject"]} is {verb} her {scene["id"]}.'
                for verb in ('putting on', 'wearing', 'taking off')
            ])
            self.assertContains(response, f'id="wear-{scene["id"]}"', count=1)

    def test_textbook_origin_and_photo_credits(self):
        response = self.client.get(reverse('english-wear'))
        book = wear.DATA_PATH.with_name('english-data.js').read_text(encoding='utf-8')
        story = book.split("id: '4b-u6-d2'", 1)[1].split("id: '4b-u6-d3'", 1)[0].replace("\\'", "'")
        for line in response.context['reading']['lines']:
            original = f"en: '{line['en']}', zh: '{line['zh']}'"
            self.assertIn(original, story)
            story = story.split(original, 1)[1]
        self.assertContains(response, '/books/primary-english-second/?unit=4b-u6&amp;tab=texts')
        self.assertEqual(len(response.context['photos']), 10)
        for key, photo in response.context['photos'].items():
            self.assertContains(response, photo['src'])
            self.assertContains(response, f'id="credit-{key}"', count=1)
            self.assertContains(response, f'href="#credit-{key}"')
            for field in ('url', 'license_url'):
                self.assertContains(response, f'href="{escape(photo[field])}"')

    def test_rejects_invalid_stages_spellings_and_pronunciations(self):
        for change, error in [
            (lambda d: d['stages'][0].update(id='hat-2'), '穿戴观察'),
            (lambda d: d['stages'][1]['steps'].pop(), '三个时刻'),
            (lambda d: d['stages'][2]['steps'][0].pop('clue'), '观察提示'),
            (lambda d: d['cards'][0]['examples'][0].update(word='put-on'), '唯一的目标动词'),
            (lambda d: d['cards'][0]['overview'].update(ipa='pʊt'), '美式音标'),
            (lambda d: d['cards'][1]['overview'].update(ipa='we r'), '美式音标'),
            (lambda d: d['cards'][2]['overview'].update(ipa='teɪk  ɑːf'), '美式音标'),
            (lambda d: d['reading']['lines'].pop(), '两组课文原句'),
        ]:
            data = json.loads(wear.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(error=error), self.assertRaisesMessage(ImproperlyConfigured, error):
                wear.prepare_topic(data)


class WearEntryTests(TestCase):
    def test_hub_chapter_home_and_mnemonic_entry(self):
        links = ('href="/english-wear/"', 'href="/english-borrow/"')
        assert_home_contains(self, *links, area='english')
        for route, params in [('grammar', {}), ('grammar', {'chapter': 'basics'}), ('english-mnemonics', {})]:
            with self.subTest(route=route, params=params):
                page = self.client.get(reverse(route), params)
                for link in links:
                    self.assertContains(page, link)
        self.assertContains(self.client.get(reverse('english-mnemonics')), 'id="confusing-usage"', count=1)
