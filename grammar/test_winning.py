import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import winning


class WinningTests(SimpleTestCase):
    def test_read_only_overview_and_review_targets(self):
        url = reverse('english-win')
        response = self.client.get(url)
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assertEqual(self.client.head(url).status_code, 200)
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, '四词速查', count=2)
        html = response.content.decode()
        self.assertLess(html.index('id="overview"'), html.index('id="score"'))
        topic = response.context
        self.assertEqual([(row['word'], row['ipa'], row['pos'], row['past']) for row in topic['overview']], [
            ('win', 'wɪn', 'v. 动词', 'won'), ('beat', 'biːt', 'v. 动词', 'beat'),
            ('lose', 'luːz', 'v. 动词', 'lost'), ('tie', 'taɪ', 'v. 动词', 'tied'),
        ])
        for row, card in zip(topic['overview'], topic['words']['cards']):
            self.assertEqual(row['word'], card['word'])
            self.assertIn(row['example'], topic['phrases'])
            self.assertEqual(sum(p['id'] == card['id'] for p in topic['phrases']), 4)
            self.assertContains(response, f'data-sp-say="{row["word"]}"')
            self.assertNotContains(response, f'data-sp-say="{escape(card["wrong"]["bad"])}"')
        self.assertContains(response, 'data-sp-say="won"')
        self.assertEqual(len(topic['extensions']), 2)
        self.assertContains(response, 'data-sp-quiz="win-quiz"')
        self.assertContains(response, 'data-sp-question=', count=24)
        for question in topic['quiz']['questions']:
            self.assertContains(response, f'id="{question["target"]}"', count=1)

    def test_score_phases_and_team_perspectives_without_scripts(self):
        response = self.client.get(reverse('english-win'))
        score = response.context['score']
        self.assertEqual(score['photo']['id'], 'soccer')
        self.assertEqual([(team['en'], team['goals']) for team in score['teams']], [('Reds', 2), ('Blues', 1)])
        self.assertEqual([s['id'] for s in score['states']], list(winning.STATES))
        for state in score['states']:
            self.assertContains(response, f'data-result="{state["id"]}"', count=1)
            for line in state['lines']:
                self.assertNotIn('{', line['en'] + line['zh'])
                self.assertContains(response, f'data-sp-say="{escape(line["en"])}"')
        for en in ["We're winning by one goal.", "We're losing to the Reds.", "We're tied at two.",
                   'We beat the Blues two to one.', 'We lost by one goal.', 'Neither team won.']:
            self.assertContains(response, f'data-sp-say="{escape(en)}"')
        self.assertContains(response, 'data-score-delta=', count=4)

    def test_textbook_story_and_opposite_word_cards(self):
        response = self.client.get(reverse('english-win'))
        book = winning.DATA_PATH.with_name('english-data.js').read_text(encoding='utf-8').replace("\\'", "'")
        reading = response.context['reading']
        story = book.split("id: '4b-u3-d2'", 1)[1].split("id: '4b-u3-d3'", 1)[0]
        for key, who in [('speech', 'Lingling'), ('ending', '主持人')]:
            line = reading[key]
            original = f"en: '{line['en']}', zh: '{line['zh']}'"
            self.assertIn(original, story)
            self.assertIn(f"who: '{who}'", next(row for row in story.splitlines() if original in row))
            self.assertContains(response, f'data-sp-say="{escape(line["en"])}"')
        self.assertNotIn(reading['retell']['en'], story)
        self.assertContains(response, '自编复述')
        self.assertContains(response, escape(reading['url']))
        for card, unit in zip(reading['cards'], ('4b-u3', '4a-u1')):
            word = card['word']
            self.assertIn(f"w('{word}',", book.split(f"id: '{unit}',", 1)[1].split('    ],', 1)[0])
            self.assertIn(f"en: '{card['en']}', zh: '{card['zh']}'", book.split(f"'{word}': [", 1)[-1])
            self.assertIn(f'?unit={unit}&tab=words#w-', card['url'])
            self.assertContains(response, escape(card['url']))

    def test_every_photo_has_a_credit_and_a_link(self):
        response = self.client.get(reverse('english-win'))
        photos = response.context['photos']
        self.assertEqual(len(photos), 13)
        for key, photo in photos.items():
            self.assertContains(response, photo['src'])
            self.assertContains(response, f'id="credit-{key}"', count=1)
            self.assertContains(response, f'href="#credit-{key}"')
            for field in ('url', 'license_url'):
                self.assertContains(response, f'href="{escape(photo[field])}"')

    def test_inconsistent_sources_rejected(self):
        for change, message in [
            (lambda d: d['score']['states'].pop(), '各三种比分关系'),
            (lambda d: d['score']['states'][0]['lines'][0].update(word='won'), '播报词形不符'),
            (lambda d: d['score']['states'][1]['lines'][0].update(zh='正在落后'), '中英文播报参数不对应'),
            (lambda d: d['score']['states'][2]['lines'][0].update(after=' at {n}.', zh='{n} 分'), '不能代入'),
            (lambda d: d['reading']['speech'].update(word='won'), '玲玲的原话'),
            (lambda d: d['reading']['cards'].reverse(), '教材词卡'),
            (lambda d: d['reading'].pop('anchor'), '教材定位'),
            (lambda d: d['pairs'][0]['b'].update(en='won Leo'), '搭配与动词不符'),
        ]:
            data = json.loads(winning.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                winning.prepare_topic(data)


class WinningEntryTests(TestCase):
    def test_home_hub_chapter_and_mnemonics(self):
        links = ('href="/english-win/"', 'href="/english-make/"')
        assert_home_contains(self, *links, area='english')
        for route, params in [('grammar', {}), ('grammar', {'chapter': 'basics'}), ('english-mnemonics', {})]:
            with self.subTest(route=route, params=params):
                page = self.client.get(reverse(route), params)
                for link in links:
                    self.assertContains(page, link)
