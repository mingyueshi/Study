import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import finding


class FindingTests(SimpleTestCase):
    def test_read_only_overview_and_review_targets(self):
        url = reverse('english-find')
        response = self.client.get(url)
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assertEqual(self.client.head(url).status_code, 200)
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, '四词速查', count=2)
        html = response.content.decode()
        self.assertLess(html.index('id="overview"'), html.index('id="trail"'))
        topic = response.context
        self.assertEqual([(row['word'], row['ipa'], row['pos'], row['past']) for row in topic['overview']], [
            ('look for', 'lʊk fɔːr', '短语动词', 'looked for'), ('find', 'faɪnd', 'v. 动词', 'found'),
            ('find out', 'faɪnd aʊt', '短语动词', 'found out'), ('search', 'sɝːtʃ', 'v. 动词', 'searched'),
        ])
        for row, card in zip(topic['overview'], topic['words']['cards']):
            self.assertEqual(row['word'], card['word'])
            self.assertIn(row['example'], topic['phrases'])
            self.assertEqual(sum(p['id'] == card['id'] for p in topic['phrases']), 4)
            self.assertContains(response, f'data-sp-say="{row["word"]}"')
            self.assertNotContains(response, f'data-sp-say="{escape(card["wrong"]["bad"])}"')
        self.assertNotContains(response, 'data-sp-say="find-out"')
        self.assertEqual(len(topic['extensions']), 2)
        self.assertContains(response, 'data-sp-quiz="find-quiz"')
        self.assertContains(response, 'data-sp-question=', count=24)
        for question in topic['quiz']['questions']:
            self.assertContains(response, f'id="{question["target"]}"', count=1)

    def test_find_out_is_not_split_at_the_prefix(self):
        forms = ['find', 'find out', 'finds out', 'found', 'found out', 'finding out']
        self.assertEqual(finding.VERB.findall(', '.join(forms) + ', finder, research'), forms)
        with self.assertRaisesMessage(ImproperlyConfigured, '需高亮唯一的目标动词'):
            finding.TOPIC.sentence({'before': 'I ', 'word': 'found', 'after': ' out why.', 'zh': '我查明了原因。'}, '查明')

    def test_animals_and_observation_notes(self):
        response = self.client.get(reverse('english-find'))
        scenes = response.context['trail']
        self.assertEqual([scene['id'] for scene in scenes], ['cat', 'frog', 'bird'])
        for scene in scenes:
            self.assertEqual(scene['photo']['id'], scene['id'])
            self.assertContains(response, f'id="trail-{scene["id"]}"', count=1)
            self.assertIn(scene['answer'], scene['note'])
            for step, family in [('seek', 'look-for'), ('found', 'find'), ('fact', 'find-out')]:
                self.assertEqual(scene[step]['family'], family)
                self.assertContains(response, f'data-sp-say="{escape(scene[step]["en"])}"')
        self.assertContains(response, 'data-trail-choice="yes"', count=3)
        self.assertContains(response, 'data-trail-choice="no"', count=3)

    def test_original_dialogues_and_unit_links(self):
        response = self.client.get(reverse('english-find'))
        book = finding.DATA_PATH.with_name('english-data.js').read_text(encoding='utf-8').replace("\\'", "'")
        for reading in response.context['reading']:
            story = book.split(f"id: '{reading['id']}'", 1)[1].split('    lines: [', 1)[1].split('    ],', 1)[0]
            example = reading['example']
            original = f"en: '{example['en']}', zh: '{example['zh']}'"
            self.assertIn(original, story)
            self.assertIn(f"who: '{reading['speaker']}'", next(line for line in story.splitlines() if original in line))
        for term, unit in [('second', '4b-u6'), ('second', '4b-u5'), ('first', '4a-u6')]:
            self.assertContains(response, f'/books/primary-english-{term}/?unit={unit}&amp;tab=texts')

    def test_every_photo_has_a_credit_and_a_link(self):
        response = self.client.get(reverse('english-find'))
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
            (lambda d: d['trail'].pop(), '三处实景'),
            (lambda d: d['trail'][0].update(box=[10, 10, True, 3]), '需要四个百分数'),
            (lambda d: d['trail'][0].update(box=[90, 10, 15, 20]), '必须在原图内'),
            (lambda d: d['trail'][1].update(note='不知道。'), '可从记录中读出'),
            (lambda d: d['trail'][2]['fact'].update(word='found'), '需要用 found out'),
            (lambda d: d['reading'][1].update(word='found'), '教材词形'),
            (lambda d: d['reading'][2].update(id='4b-u6-d2'), '原文编号'),
            (lambda d: d['phrases'][0].update(en='find out how'), '搭配与动词不符'),
        ]:
            data = json.loads(finding.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                finding.prepare_topic(data)


class FindingEntryTests(TestCase):
    def test_home_hub_chapter_and_mnemonics(self):
        links = ('href="/english-find/"', 'href="/english-senses/"')
        assert_home_contains(self, *links, area='english')
        for route, params in [('grammar', {}), ('grammar', {'chapter': 'basics'}), ('english-mnemonics', {})]:
            with self.subTest(route=route, params=params):
                page = self.client.get(reverse(route), params)
                for link in links:
                    self.assertContains(page, link)
