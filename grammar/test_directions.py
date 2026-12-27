import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import directions


class DirectionsTests(SimpleTestCase):
    def test_read_only_overview_and_review_targets(self):
        url = reverse('english-directions')
        response = self.client.get(url)
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assertEqual(self.client.head(url).status_code, 200)
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, '五词速查', count=2)
        html = response.content.decode()
        self.assertLess(html.index('id="overview"'), html.index('id="route"'))
        topic = response.context
        self.assertEqual([(row['word'], row['ipa'], row['pos'], row['past']) for row in topic['overview']], [
            ('walk', 'wɑːk', 'v. 动词', 'walked'), ('turn', 'tɝːn', 'v. 动词', 'turned'),
            ('cross', 'krɑːs', 'v. 动词', 'crossed'), ('pass', 'pæs', 'v. 动词', 'passed'),
            ('stop', 'stɑːp', 'v. 动词', 'stopped'),
        ])
        for row, card in zip(topic['overview'], topic['words']['cards']):
            self.assertEqual(row['word'], card['word'])
            self.assertIn(row['example'], topic['phrases'])
            self.assertEqual(sum(p['id'] == card['id'] for p in topic['phrases']), 4)
            self.assertContains(response, f'data-sp-say="{row["word"]}"')
            self.assertNotContains(response, f'data-sp-say="{escape(card["wrong"]["bad"])}"')
        self.assertContains(response, 'data-sp-say="stopped"')
        self.assertEqual(len(topic['extensions']), 2)
        self.assertContains(response, 'data-sp-quiz="directions-quiz"')
        self.assertContains(response, 'data-sp-question=', count=30)
        for question in topic['quiz']['questions']:
            self.assertContains(response, f'id="{question["target"]}"', count=1)

    def test_reverse_trip_and_turns_relative_to_current_heading(self):
        response = self.client.get(reverse('english-directions'))
        out, back = response.context['route']['trips']
        self.assertContains(response, 'data-way-step=', count=14)
        self.assertContains(response, 'data-way-choice ', count=28)
        for trip, other, directions_expected in [(out, back, ['转向图下方', '转向图右方']),
                                                  (back, out, ['转向图上方', '转向图左方'])]:
            self.assertEqual(trip['steps'][-1]['x'], other['start']['x'])
            self.assertEqual(trip['steps'][-1]['y'], other['start']['y'])
            self.assertEqual(len(trip['steps']), 7)
            self.assertEqual([s['choices'][0] for s in trip['steps'] if s['example']['family'] == 'turn'],
                             directions_expected)
            self.assertEqual({step['example']['family'] for step in trip['steps']}, set(directions.WORDS))
            previous = trip['start']
            for step in trip['steps']:
                self.assertContains(response, f'data-sp-say="{step["example"]["en"]}"')
                self.assertEqual(len(set(step['choices'])), 2)
                if step['example']['family'] == 'turn':
                    self.assertEqual((previous['x'], previous['y']), (step['x'], step['y']))
                    angle = 90 if ' right ' in step['example']['en'] else -90
                    self.assertEqual((previous['angle'] + angle) % 360, step['angle'])
                else:
                    self.assertEqual(previous['angle'], step['angle'])
                    if step['id'] == 'bridge':
                        self.assertLess(min(previous['y'], step['y']), 187)
                        self.assertGreater(max(previous['y'], step['y']), 326)
                    if step['id'] == 'bakery':
                        self.assertLess(min(previous['x'], step['x']), 514)
                        self.assertGreater(max(previous['x'], step['x']), 514)
                previous = step

    def test_original_dialogues_and_unit_links(self):
        response = self.client.get(reverse('english-directions'))
        book = directions.DATA_PATH.with_name('english-data.js').read_text(encoding='utf-8').replace("\\'", "'")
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
        self.assertContains(response, '/books/primary-english-first/?unit=4a-u6&amp;tab=texts#dialogue-', count=3)

    def test_every_photo_has_a_credit_and_a_link(self):
        response = self.client.get(reverse('english-directions'))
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
            (lambda d: d['route'].pop('back'), '往返两条路线'),
            (lambda d: d['route']['moves'].pop('bridge'), '地标口令'),
            (lambda d: d['route']['moves']['museum'].update(after=' to the park.'), '地标或选项'),
            (lambda d: d['route']['moves']['bakery'].pop('hint'), '地标或选项'),
            (lambda d: d['reading'][0]['lines'][0].update(word='Walk'), '说话人或重点词'),
            (lambda d: d['reading'][1].update(id='4b-u2-d2'), '课文编号'),
            (lambda d: d['reading'][2].pop('anchor'), '原文定位'),
            (lambda d: d['reading'][2]['lines'][1].update(after=' the road.'), '完整原句'),
            (lambda d: d['phrases'][0].update(en='pass the bakery'), '搭配与动词不符'),
        ]:
            data = json.loads(directions.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                directions.prepare_topic(data)


class DirectionsEntryTests(TestCase):
    def test_home_hub_chapter_and_mnemonics(self):
        links = ('href="/english-directions/"', 'href="/english-clean/"')
        assert_home_contains(self, *links, area='english')
        for route, params in [('grammar', {}), ('grammar', {'chapter': 'basics'}), ('english-mnemonics', {})]:
            with self.subTest(route=route, params=params):
                page = self.client.get(reverse(route), params)
                for link in links:
                    self.assertContains(page, link)
