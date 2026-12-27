import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import catching


class CatchingTests(SimpleTestCase):
    def test_read_only_overview_and_review_targets(self):
        url = reverse('english-catch')
        response = self.client.get(url)
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assertEqual(self.client.head(url).status_code, 200)
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, '五词速查', count=2)
        html = response.content.decode()
        self.assertLess(html.index('id="overview"'), html.index('id="bus"'))
        topic = response.context
        self.assertEqual([(row['word'], row['ipa'], row['pos'], row['past']) for row in topic['overview']], [
            ('leave', 'liːv', 'v. 动词', 'left'), ('arrive', 'əˈraɪv', 'v. 动词', 'arrived'),
            ('wait', 'weɪt', 'v. 动词', 'waited'), ('catch', 'kætʃ', 'v. 动词', 'caught'),
            ('miss', 'mɪs', 'v. 动词', 'missed'),
        ])
        for row, card in zip(topic['overview'], topic['words']['cards']):
            self.assertEqual(row['word'], card['word'])
            self.assertIn(row['example'], topic['phrases'])
            self.assertEqual(sum(p['id'] == card['id'] for p in topic['phrases']), 4)
            self.assertContains(response, f'data-sp-say="{row["word"]}"')
            self.assertNotContains(response, f'data-sp-say="{escape(card["wrong"]["bad"])}"')
        self.assertContains(response, 'data-sp-say="caught"')
        self.assertEqual(len(topic['extensions']), 2)
        self.assertContains(response, 'data-sp-quiz="catch-quiz"')
        self.assertContains(response, 'data-sp-question=', count=30)
        for question in topic['quiz']['questions']:
            self.assertContains(response, f'id="{question["target"]}"', count=1)

    def test_each_start_and_walk_gives_a_consistent_story(self):
        response = self.client.get(reverse('english-catch'))
        bus = response.context['bus']
        cases = bus['cases']
        self.assertEqual((bus['first'], bus['close'], bus['second']), ('08:00', '08:02', '08:15'))
        self.assertEqual(len(cases['starts']), 13)
        self.assertEqual(bus['walks'], (5, 8, 12))
        self.assertEqual(bus['initial']['time'], '08:01')
        self.assertContains(response, 'data-bus-state="boarding"')
        self.assertContains(response, 'data-sp-say="I caught the first bus."')
        for start, first in cases['starts'].items():
            self.assertEqual(first['en'], f'I left home at {start // 60:02}:{start % 60:02}.')
            for walk in bus['walks']:
                at = start + walk
                situation = cases['arrivals'][at]
                lines = [line['en'] for line in situation['lines']]
                with self.subTest(start=start, walk=walk):
                    self.assertEqual(lines[0], f'I arrived at the bus stop at {at // 60:02}:{at % 60:02}.')
                    if at < 480:
                        wait = 480 - at
                        unit = 'minute' if wait == 1 else 'minutes'
                        self.assertEqual(situation['state'], 'early')
                        self.assertEqual(lines[1:], [f'I waited {wait} {unit} for the bus.', 'I caught the first bus.'])
                    elif at < 482:
                        self.assertEqual(situation['state'], 'boarding')
                        self.assertEqual(lines[1:], ["I didn't have to wait.", 'I caught the first bus.'])
                    else:
                        self.assertEqual(situation['state'], 'late')
                        self.assertEqual(lines[1:], ['I missed the first bus.',
                                                     f'I waited {495 - at} minutes for the next bus.'])

    def test_three_time_challenges_have_reachable_solutions(self):
        bus = catching.load_topic()['bus']
        arrivals = bus['cases']['arrivals']
        tasks = bus['tasks']
        self.assertEqual([(arrivals[t['at']]['state'], arrivals[t['at']]['wait']) for t in tasks],
                         [('early', 3), ('boarding', 0), ('late', 5)])
        for task in tasks:
            self.assertTrue(any(task['at'] - walk in bus['cases']['starts'] for walk in bus['walks']))

    def test_original_stories_and_added_phrase_belong_to_correct_units(self):
        response = self.client.get(reverse('english-catch'))
        book = catching.DATA_PATH.with_name('english-data.js').read_text(encoding='utf-8').replace("\\'", "'")
        spring, family, card = response.context['reading']
        for scene in (spring, family):
            story = book.split(f"id: '{scene['id']}'", 1)[1].split('    lines: [', 1)[1].split('    ],', 1)[0]
            line = scene['example']
            self.assertIn(f"en: '{line['en']}', zh: '{line['zh']}'", story)
            self.assertIn('unit=' + scene['id'][:5] + '&tab=texts#dialogue-', scene['url'])
            self.assertContains(response, escape(scene['url']))
            self.assertContains(response, f'data-sp-say="{escape(line["en"])}"')
        path = catching.DATA_PATH.parent / 'english-expressions' / '4b-u4.json'
        phrases = json.loads(path.read_text(encoding='utf-8'))['miss']['phrases']
        self.assertIn([card['example']['en'], card['example']['zh']], phrases)
        self.assertIn('unit=4b-u4&tab=words#w-', card['url'])
        self.assertContains(response, escape(card['url']))

    def test_every_photo_has_a_credit_and_a_link(self):
        response = self.client.get(reverse('english-catch'))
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
            (lambda d: d['bus']['lines']['waited'].update(zh='等了一会儿'), '中英文时间'),
            (lambda d: d['bus']['lines']['caught'].update(word='missed'), '词形'),
            (lambda d: d['bus']['tasks'][0].update(at=490), '倒推时间'),
            (lambda d: d['reading'][0]['example'].update(before='Just '), '保留原文'),
            (lambda d: d['reading'][1].update(id='4b-u2-d1'), '两篇课文'),
            (lambda d: d['reading'][2].update(anchor='dialogue-x'), '原文定位'),
            (lambda d: d['pairs'][1]['b'].update(photo='missing'), '没有对应照片'),
            (lambda d: d['phrases'][0].update(en='miss the train'), '搭配与动词不符'),
        ]:
            data = json.loads(catching.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                catching.prepare_topic(data)


class CatchingEntryTests(TestCase):
    def test_home_hub_chapter_and_mnemonics(self):
        links = ('href="/english-catch/"', 'href="/english-cook/"')
        assert_home_contains(self, *links, area='english')
        for route, params in [('grammar', {}), ('grammar', {'chapter': 'basics'}), ('english-mnemonics', {})]:
            with self.subTest(route=route, params=params):
                page = self.client.get(reverse(route), params)
                for link in links:
                    self.assertContains(page, link)
