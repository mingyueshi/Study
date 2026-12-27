import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import opening


class OpeningTests(SimpleTestCase):
    def test_read_only_overview_and_review_targets(self):
        url = reverse('english-open')
        response = self.client.get(url)
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assertEqual(self.client.head(url).status_code, 200)
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, '五词速查', count=2)
        html = response.content.decode()
        self.assertLess(html.index('id="overview"'), html.index('id="room"'))
        topic = response.context
        self.assertEqual([(row['word'], row['ipa'], row['pos'], row['past']) for row in topic['overview']], [
            ('open', 'ˈoʊ.pən', 'v. 动词', 'opened'), ('close', 'kloʊz', 'v. 动词', 'closed'),
            ('lock', 'lɑːk', 'v. 动词', 'locked'), ('turn on', 'tɝːn ɑːn', '短语动词', 'turned on'),
            ('turn off', 'tɝːn ɑːf', '短语动词', 'turned off'),
        ])
        for row, card in zip(topic['overview'], topic['words']['cards']):
            self.assertEqual(row['word'], card['word'])
            self.assertIn(row['example'], topic['phrases'])
            self.assertEqual(sum(p['id'] == card['id'] for p in topic['phrases']), 4)
            self.assertContains(response, f'data-sp-say="{row["word"]}"')
            self.assertNotContains(response, f'data-sp-say="{escape(card["wrong"]["bad"])}"')
        self.assertContains(response, 'data-sp-say="turned off"')
        self.assertEqual(len(topic['extensions']), 2)
        self.assertContains(response, 'data-sp-quiz="open-quiz"')
        self.assertContains(response, 'data-sp-question=', count=30)
        for question in topic['quiz']['questions']:
            self.assertContains(response, f'id="{question["target"]}"', count=1)

    def test_door_edges_do_not_lock_on_close_or_open_on_unlock(self):
        room = opening.load_topic()['room']
        self.assertEqual(room['initial'], {'door': 'closed', 'lamp': 'off', 'tv': 'on'})
        actions = room['model']['actions']
        self.assertEqual(len(actions), 8)
        self.assertEqual({key: (row['start'], row['end']) for key, row in actions.items()
                          if row['device'] == 'door'}, {
            'open': ('closed', 'open'), 'close': ('open', 'closed'),
            'lock': ('closed', 'locked'), 'unlock': ('locked', 'closed'),
        })
        self.assertEqual(actions['unlock']['reported']['en'], 'I unlocked the door.')
        self.assertEqual(actions['unlock']['result']['en'], 'The door is closed.')
        self.assertEqual(actions['lamp-on']['command']['en'], 'Turn on the lamp.')
        self.assertEqual(actions['tv-off']['reported']['en'], 'I turned off the TV.')

    def test_missions_run_to_the_advertised_states(self):
        room = opening.load_topic()['room']
        seen = set()
        for task, final in zip(room['tasks'], [('closed', 'on', 'off'), ('locked', 'off', 'off'), ('open', 'off', 'on')]):
            current = task['start'].copy()
            for step in task['steps']:
                row = room['model']['actions'][step]
                device = row['device']
                self.assertEqual(current[device], row['start'])
                self.assertNotEqual(row['start'], row['end'])
                current[device] = row['end']
                self.assertEqual(row['result'], room['model']['states'][device][current[device]])
                seen.add(step)
            self.assertEqual(tuple(current[name] for name in ('door', 'lamp', 'tv')), final)
        self.assertEqual(seen, set(opening.MOVES))

    def test_word_card_links_and_exact_examples(self):
        response = self.client.get(reverse('english-open'))
        source = opening.DATA_PATH.with_name('english-data.js').read_text(encoding='utf-8')
        for row in response.context['reading']:
            key, example = row['id'], row['example']
            card = source.split(f"  '{key}': [\n", 1)[1].split('  ],', 1)[0]
            self.assertIn(f"en: '{example['en']}', zh: '{example['zh']}'", card)
            self.assertIn('unit=' + opening.BOOKS[key][0] + '&tab=words#w-', row['url'])
            self.assertContains(response, escape(row['url']))
            self.assertContains(response, f'data-sp-say="{escape(example["en"])}"')

    def test_every_photo_has_a_credit_and_a_link(self):
        response = self.client.get(reverse('english-open'))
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
            (lambda d: d['room']['actions'].pop('unlock'), '缺少开关动作'),
            (lambda d: d['room']['states']['door'].pop('locked'), '缺少状态'),
            (lambda d: d['room']['actions']['lamp-off'].update(past=''), '缺少指令'),
            (lambda d: d['room']['tasks'][1].update(steps=['lock']), '无法按顺序执行'),
            (lambda d: d['room']['tasks'][2].update(steps=['open']), '无法按顺序执行'),
            (lambda d: d['room']['tasks'][0].update(start={'door': 'closed'}), '初始状态'),
            (lambda d: d['room']['tasks'][2].update(steps=['unlock', 'open']), '覆盖全部动作'),
            (lambda d: d['reading'][0]['example'].update(after=' the TV'), '保留词卡原句'),
            (lambda d: d['reading'][1].update(anchor='bad'), '缺少词卡定位'),
            (lambda d: d['pairs'][1]['b'].update(photo='missing'), '没有对应照片'),
            (lambda d: d['phrases'][0].update(en='lock the door'), '搭配与动词不符'),
        ]:
            data = json.loads(opening.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                opening.prepare_topic(data)


class OpeningEntryTests(TestCase):
    def test_home_hub_chapter_and_mnemonics(self):
        links = ('href="/english-open/"', 'href="/english-buy/"')
        assert_home_contains(self, *links, area='english')
        for route, params in [('grammar', {}), ('grammar', {'chapter': 'basics'}), ('english-mnemonics', {})]:
            with self.subTest(route=route, params=params):
                page = self.client.get(reverse(route), params)
                for link in links:
                    self.assertContains(page, link)
