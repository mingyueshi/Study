import json

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import rising


class RisingTests(SimpleTestCase):
    def test_read_only_overview_and_review_targets(self):
        url = reverse('english-rise')
        response = self.client.get(url)
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assertEqual(self.client.head(url).status_code, 200)
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, '五词速查', count=2)
        html = response.content.decode()
        self.assertLess(html.index('id="overview"'), html.index('id="field"'))
        topic = response.context
        self.assertEqual([(row['word'], row['ipa'], row['pos'], row['past']) for row in topic['overview']], [
            ('rise', 'raɪz', 'v. 动词', 'rose'), ('raise', 'reɪz', 'v. 动词', 'raised'),
            ('fall', 'fɑːl', 'v. 动词', 'fell'), ('lower', 'ˈloʊ.ɚ', 'v. 动词', 'lowered'),
            ('drop', 'drɑːp', 'v. 动词', 'dropped'),
        ])
        for row, card in zip(topic['overview'], topic['words']['cards']):
            self.assertEqual(row['word'], card['word'])
            self.assertIn(row['example'], topic['phrases'])
            self.assertEqual(sum(p['id'] == card['id'] for p in topic['phrases']), 4)
            self.assertContains(response, f'data-sp-say="{row["word"]}"')
            self.assertNotContains(response, f'data-sp-say="{escape(card["wrong"]["bad"])}"')
        self.assertContains(response, 'id="field-flag"', count=1)
        self.assertContains(response, 'aria-labelledby="field-flag"', count=1)
        self.assertContains(response, 'data-sp-say="dropped"')
        self.assertEqual(len(topic['extensions']), 2)
        self.assertContains(response, 'data-sp-quiz="rise-quiz"')
        self.assertContains(response, 'data-sp-question=', count=30)
        for question in topic['quiz']['questions']:
            self.assertContains(response, f'id="{question["target"]}"', count=1)

    def test_two_views_of_the_same_event(self):
        field = rising.load_topic()['field']
        self.assertEqual(field['initial'], {'flag': 'middle', 'ball': 'high'})
        actions = {a['id']: a for a in field['actions']}
        for key, actor, result in [
            ('raise-flag', 'I raised the flag.', 'The flag rose.'),
            ('lower-flag', 'I lowered the flag.', 'The flag came down.'),
            ('pick', 'I picked up the ball.', 'The ball rose off the mat.'),
            ('raise-ball', 'I raised the ball.', 'The ball rose with the claw.'),
            ('lower-ball', 'I lowered the ball.', 'The ball moved down with the claw.'),
            ('drop', 'I dropped the ball.', 'The ball fell onto the mat.'),
        ]:
            self.assertEqual(actions[key]['actor']['en'], actor)
            self.assertEqual(actions[key]['result']['en'], result)
        self.assertEqual(actions['lower-ball']['moves'], {'high': 'low'})
        self.assertEqual(actions['drop']['moves'], {'low': 'mat', 'high': 'mat'})

    def test_missions_cover_every_move_and_finish_as_described(self):
        model = rising.load_topic()['field']['model']
        tested = set()
        for task, end in zip(model['tasks'], [('top', 'low'), ('top', 'mat'), ('bottom', 'mat')]):
            state = task['start'].copy()
            for step in task['steps']:
                action = model['actions'][step]
                key = action['device']
                tested.add((step, state[key]))
                state[key] = action['moves'][state[key]]
            self.assertEqual((state['flag'], state['ball']), end)
        self.assertEqual(len(tested), 9)

    def test_word_card_links_and_exact_examples(self):
        response = self.client.get(reverse('english-rise'))
        source = rising.DATA_PATH.with_name('english-data.js').read_text(encoding='utf-8')
        for row in response.context['reading']:
            key, example = row['id'], row['phrase']
            self.assertNotEqual(example['en'], row['example']['en'])
            card = source.split(f"  '{key}': [\n", 1)[1].split('  ],', 1)[0]
            self.assertIn(f"en: '{example['en']}', zh: '{example['zh']}'", card)
            self.assertIn('unit=' + rising.BOOKS[key][0] + '&tab=words#w-', row['url'])
            self.assertContains(response, escape(row['url']))
            self.assertContains(response, f'data-sp-say="{escape(example["en"])}"')

    def test_every_photo_has_a_credit_and_a_link(self):
        response = self.client.get(reverse('english-rise'))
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
            (lambda d: d['field']['actions'].pop('drop'), '缺少运动场动作'),
            (lambda d: d['field']['actions']['drop']['result'].update(word='rose'), '物体变化'),
            (lambda d: d['field']['states']['ball'].pop('mat'), '位置'),
            (lambda d: d['field']['tasks'].pop(), '三组运动场指令'),
            (lambda d: d['field']['tasks'][0].update(start={'flag': 'top'}), '起点不符'),
            (lambda d: d['field']['tasks'][0].update(steps=['release']), '未知动作'),
            (lambda d: d['field']['tasks'][0].update(steps=['drop']), '无法执行'),
            (lambda d: d['field']['tasks'][0].update(steps=['raise-flag']), '覆盖各位置'),
            (lambda d: d['reading'][0]['example'].update(word='give'), '唯一的目标动词'),
            (lambda d: d['reading'][1].update(anchor='bad'), '缺少词卡定位'),
            (lambda d: d['pairs'][1]['b'].update(photo='missing'), '没有对应照片'),
            (lambda d: d['phrases'][0].update(en='raise a flag'), '搭配与动词不符'),
        ]:
            data = json.loads(rising.DATA_PATH.read_text(encoding='utf-8'))
            change(data)
            with self.subTest(message=message), self.assertRaisesMessage(ImproperlyConfigured, message):
                rising.prepare_topic(data)


class RisingEntryTests(TestCase):
    def test_home_hub_chapter_and_mnemonics(self):
        links = ('href="/english-rise/"', 'href="/english-pour/"')
        assert_home_contains(self, *links, area='english')
        for route, params in [('grammar', {}), ('grammar', {'chapter': 'basics'}), ('english-mnemonics', {})]:
            with self.subTest(route=route, params=params):
                page = self.client.get(reverse(route), params)
                for link in links:
                    self.assertContains(page, link)
