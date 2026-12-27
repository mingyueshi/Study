import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import cleaning


class CleaningTests(SimpleTestCase):
    def test_read_only_overview_and_review_targets(self):
        url = reverse('english-clean')
        response = self.client.get(url)
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assertEqual(self.client.head(url).status_code, 200)
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, '五词速查', count=2)
        html = response.content.decode()
        self.assertLess(html.index('id="overview"'), html.index('id="desk"'))
        topic = response.context
        self.assertEqual([(row['word'], row['ipa'], row['pos'], row['past']) for row in topic['overview']], [
            ('tidy', 'ˈtaɪ.di', 'v. 动词\nadj. 形容词', 'tidied'),
            ('clean', 'kliːn', 'v. 动词\nadj. 形容词', 'cleaned'),
            ('wash', 'wɑːʃ', 'v. 动词', 'washed'), ('wipe', 'waɪp', 'v. 动词', 'wiped'),
            ('sweep', 'swiːp', 'v. 动词', 'swept'),
        ])
        for row, card in zip(topic['overview'], topic['words']['cards']):
            self.assertEqual(row['word'], card['word'])
            self.assertIn(row['example'], topic['phrases'])
            self.assertEqual(sum(p['id'] == card['id'] for p in topic['phrases']), 4)
            self.assertContains(response, f'data-sp-say="{row["word"]}"')
            self.assertNotContains(response, f'data-sp-say="{escape(card["wrong"]["bad"])}"')
        self.assertContains(response, 'data-sp-say="swept"')
        self.assertEqual(len(topic['extensions']), 2)
        self.assertContains(response, 'data-sp-quiz="clean-quiz"')
        self.assertContains(response, 'data-sp-question=', count=30)
        for question in topic['quiz']['questions']:
            self.assertContains(response, f'id="{question["target"]}"', count=1)

    def test_actions_and_descriptions_of_all_four_states(self):
        response = self.client.get(reverse('english-clean'))
        desk = response.context['desk']
        self.assertEqual([t['id'] for t in desk['tasks']], ['tidy', 'clean', 'both'])
        self.assertEqual([a['example']['word'] for a in desk['actions']], ['tidied', 'cleaned'])
        self.assertContains(response, 'data-desk-action=', count=2)
        self.assertContains(response, 'data-desk-state=', count=4)
        self.assertEqual([s['en'] for s in desk['states']], [
            'The desk is messy and dirty.', 'The desk is tidy but still dirty.',
            'The desk is clean but still messy.', 'The desk is clean and tidy.',
        ])
        for row in desk['states']:
            self.assertContains(response, f'data-sp-say="{row["en"]}"')
            self.assertContains(response, f'data-alt="{row["alt"]}"')

    def test_original_dialogues_and_unit_links(self):
        response = self.client.get(reverse('english-clean'))
        book = cleaning.DATA_PATH.with_name('english-data.js').read_text(encoding='utf-8').replace("\\'", "'")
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
        self.assertContains(response, '/books/primary-english-first/?unit=4a-u2&amp;tab=texts#dialogue-', count=3)

    def test_every_photo_has_a_credit_and_a_link(self):
        response = self.client.get(reverse('english-clean'))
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
            (lambda d: d['desk']['states'].reverse(), '四种状态'),
            (lambda d: d['desk']['actions'].reverse(), '两个动作'),
            (lambda d: d['desk']['actions'][0]['example'].update(word='cleaned'), '过去式复述'),
            (lambda d: d['desk']['states'][1].update(en='The desk is clean but still messy.'), '状态与图示不符'),
            (lambda d: d['desk']['states'][2].pop('alt'), '状态与图示不符'),
            (lambda d: d['desk']['states'][3].pop('hint'), '任务和提示'),
            (lambda d: d['reading'][0]['lines'][0].update(word='Wipe'), '说话人或重点词'),
            (lambda d: d['reading'][1].update(id='4b-u2-d2'), '课文编号'),
            (lambda d: d['reading'][2].pop('anchor'), '原文定位'),
            (lambda d: d['phrases'][0].update(en='wash the dishes'), '搭配与动词不符'),
        ]:
            data = json.loads(cleaning.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                cleaning.prepare_topic(data)


class CleaningEntryTests(TestCase):
    def test_home_hub_chapter_and_mnemonics(self):
        links = ('href="/english-clean/"', 'href="/english-grow/"')
        assert_home_contains(self, *links, area='english')
        for route, params in [('grammar', {}), ('grammar', {'chapter': 'basics'}), ('english-mnemonics', {})]:
            with self.subTest(route=route, params=params):
                page = self.client.get(reverse(route), params)
                for link in links:
                    self.assertContains(page, link)
