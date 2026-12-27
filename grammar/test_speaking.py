import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import speaking


class SpeakingContentTests(SimpleTestCase):
    def test_opening_overview_and_extra_examples_are_readable(self):
        response = self.client.get(reverse('english-speaking'))
        topic = response.context
        rows = topic['overview']
        self.assertEqual([(r['word'], r['ipa'], r['past']) for r in rows], [
            ('say', 'seɪ', 'said'), ('tell', 'tel', 'told'),
            ('speak', 'spiːk', 'spoke'), ('talk', 'tɑːk', 'talked'),
        ])
        for row in rows:
            self.assertEqual(row['example']['id'], row['word'])
            self.assertIn(row['example'], topic['phrases'])
        html = response.content.decode()
        self.assertLess(html.index('id="overview"'), html.index('id="sports"'))
        self.assertEqual(len(topic['extensions']), 2)
        for item in topic['extensions']:
            for example in item['examples']:
                self.assertContains(response, f'data-sp-say="{escape(example["en"])}"')
                self.assertContains(response, escape(example['zh']))

    def test_read_only_page_scenes_cards_and_review_targets(self):
        url = reverse('english-speaking')
        response = self.client.get(url)
        self.assertContains(response, 'say、tell、speak、talk 都是「说」')
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, 'data-sidebar-layout=".sp-sidebar"')
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)
        page = response.context
        self.assertEqual([scene['photo']['id'] for scene in page['scenes']], ['race', 'coach', 'stage', 'team'])
        for scene in page['scenes']:
            self.assertCountEqual(scene['choices'], (scene['word'], scene['other']))
            self.assertNotEqual(set(scene['choices']), {'speak', 'talk'})
            self.assertContains(response, f'data-sp-say="{escape(scene["en"])}"')
        for card in page['words']['cards']:
            self.assertEqual([row['word'] for row in card['examples']], list(speaking.FORMS[card['id']]))
            for label, form in card['forms']:
                self.assertContains(response, f'aria-label="朗读{label} {form}"')
            self.assertNotContains(response, f'data-sp-say="{escape(card["wrong"]["bad"])}"')
        self.assertEqual(len(page['phrases']), 16)
        self.assertEqual(len(page['pairs']['items']), 6)
        self.assertIn('两句都可以', page['pairs']['items'][3]['tip'])
        self.assertEqual(len(page['quiz']['questions']), 24)
        for question in page['quiz']['questions']:
            self.assertContains(response, f'id="{question["target"]}"', count=1)

    def test_photo_credits_and_safe_paths(self):
        response = self.client.get(reverse('english-speaking'))
        photos = response.context['photos']
        self.assertEqual(len(photos), 12)
        for key, photo in photos.items():
            self.assertContains(response, photo['src'])
            self.assertContains(response, f'id="credit-{key}"', count=1)
            self.assertContains(response, f'href="#credit-{key}"')
            for field in ('url', 'license_url'):
                self.assertContains(response, f'href="{escape(photo[field])}"')
        for change in ({'author': ''}, {'license_url': 'http://invalid/'}, {'file': '../race.jpg'}):
            with self.subTest(change=change), self.assertRaises(ImproperlyConfigured):
                speaking._photos({'race': {**photos['race'], **change}})

    def test_mood_chant_pairs_match_the_textbook(self):
        response = self.client.get(reverse('english-speaking'))
        self.assertContains(response, '/books/primary-english-second/?unit=4b-u2&amp;tab=texts')
        book = speaking.DATA_PATH.with_name('english-data.js').read_text(encoding='utf-8')
        chant = book.split("id: '4b-u2-d1'", 1)[1].split("id: '4b-u2-d2'", 1)[0].replace("\\'", "'")
        for verse in response.context['reading']:
            for english, chinese in [('mood', 'meaning'), ('en', 'zh')]:
                self.assertIn(f"en: '{verse[english]}', zh: '{verse[chinese]}'", chant)
                self.assertContains(response, f'data-sp-say="{escape(verse[english])}"')

    def test_rejects_mixed_forms_unmatched_scenes_and_broken_links(self):
        for change, error in [
            (lambda d: d['cards'][1]['overview'].pop('ipa'), '概览'),
            (lambda d: d['extensions'][0].update(title=''), '进阶拓展'),
            (lambda d: d['extensions'][1]['examples'][0].update(zh=''), '双语例句'),
            (lambda d: d['extensions'][0].update(examples=[d['extensions'][0]['examples'][0]] * 2), '双语例句'),
            (lambda d: d['scenes'][0].update(other='say'), '选项'),
            (lambda d: d['scenes'][2].update(other='talk'), '选项'),
            (lambda d: d['scenes'][0].update(photo='coach'), '独立照片'),
            (lambda d: d['cards'][0]['examples'][0].update(word='tell'), '词卡与例句'),
            (lambda d: d['cards'][0]['examples'][0].update(after=' hello and talk.'), '唯一的目标动词'),
            (lambda d: d['pairs'][0]['a'].update(en='said hello'), '对照的词形'),
            (lambda d: d['pairs'][1].update(id='message'), '锚点'),
            (lambda d: d['phrases'][0].update(en='a speaker'), '搭配与动词'),
            (lambda d: d['reading'][0].update(photo='none'), '没有对应照片'),
            (lambda d: d['links'][0].update(route='no-such-route'), '路由不存在'),
        ]:
            data = json.loads(speaking.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(error=error), self.assertRaisesMessage(ImproperlyConfigured, error):
                speaking.prepare_topic(data)


class SpeakingEntryTests(TestCase):
    def test_four_entry_points_and_mnemonic_anchor(self):
        link = 'href="/english-speaking/"'
        assert_home_contains(self, link, area='english')
        for route, params in [('grammar', {}), ('grammar', {'chapter': 'basics'}), ('english-mnemonics', {})]:
            with self.subTest(route=route, params=params):
                self.assertContains(self.client.get(reverse(route), params), link)
        self.assertContains(self.client.get(reverse('english-mnemonics')), 'id="say-tell"', count=1)
