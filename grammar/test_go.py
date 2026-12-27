import copy
import json

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from config.test_helpers import assert_home_contains
from . import go


class GoContentTests(SimpleTestCase):
    def test_overview_distinguishes_the_five_forms_of_go(self):
        topic = go.load_topic()
        self.assertEqual([(row['word'], row['ipa']) for row in topic['overview']], [
            ('go', 'ɡoʊ'), ('goes', 'ɡoʊz'), ('went', 'went'), ('gone', 'ɡɑːn'), ('going', 'ˈɡoʊ.ɪŋ'),
        ])
        went, gone = topic['overview'][2:4]
        self.assertIn('过去式', went['pos'])
        self.assertIn('过去分词', gone['pos'])
        self.assertIn('has gone', gone['example']['en'])
        self.assertEqual(len(topic['extensions']), 2)
        gone_example, been_example = topic['extensions'][0]['examples']
        self.assertIn('has gone to', gone_example['en'])
        self.assertEqual(gone_example['en'].replace('gone', 'been'), been_example['en'])

    def test_topic_renders_sentences_and_honours_deep_links(self):
        url = reverse('english-go')
        response = self.client.get(url)
        self.assertContains(response, 'go 出门指南')
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, 'data-sidebar-layout=".go-sidebar"')
        self.assertEqual([route['id'] for route in response.context['routes']], list(go.ROUTE_IDS))
        self.assertContains(response, 'data-go-say="Mum goes to the school at four."', count=1)
        study, visit = response.context['demo']['options']
        self.assertEqual(visit['en'].replace(' the ', ' '), study['en'])
        for route in response.context['routes']:
            for item in route['compare'] + route['examples']:
                self.assertContains(response, f'data-go-say="{escape(item["en"])}"')
        self.assertContains(response, 'data-go-say="go to the school"', count=1)
        self.assertContains(response, 'data-go-question=', count=18)
        self.assertContains(response, 'id="go-builder-frames"')
        self.assertContains(response, 'href="/books/primary-english-first/?unit=4a-u6&amp;tab=texts"')
        self.assertContains(response, 'href="/english-prepositions/#lab-transport"')
        for source in response.context['sources']:
            self.assertContains(response, f'href="{source["url"]}"')
        # 默认停在「我去上学」和第一条路。
        self.assertContains(response, 'data-go-demo="study" aria-pressed="true"', count=1)
        self.assertContains(response, 'aria-selected="true"', count=1)
        self.assertEqual(self.client.post(url).status_code, 405)

        deep = self.client.get(url, {'demo': 'visit', 'route': 'by'})
        self.assertContains(deep, 'data-go-demo="visit" aria-pressed="true"', count=1)
        self.assertContains(deep, 'id="tab-by" aria-controls="route-by" aria-selected="true"', count=1)
        fallback = self.client.get(url, {'demo': 'nope', 'route': 'nope'})
        self.assertEqual((fallback.context['demo_id'], fallback.context['route_id']), ('study', 'adverb'))

    def test_photos_have_local_files_credit_and_license(self):
        response = self.client.get(reverse('english-go'))
        photos = response.context['photos']
        self.assertEqual(len(photos), 10)
        for key, photo in photos.items():
            self.assertContains(response, f'id="credit-{key}"', count=1)
            self.assertContains(response, f'href="#credit-{key}"')
            self.assertContains(response, photo['src'])
            self.assertContains(response, photo['license_url'])
        for field, value in [('file', '../fake.jpg'), ('author', ''), ('license_url', 'http://invalid/')]:
            with self.subTest(field=field), self.assertRaises(ImproperlyConfigured):
                go._photos({'home': {**photos['home'], field: value}})

    def test_observations_and_contrasts_are_validated(self):
        data = json.loads(go.DATA_PATH.read_text(encoding='utf-8'))
        for keys, value, message in [
            (('overview', 1, 'id'), 'go', '词形速查需依次'),
            (('overview', 2, 'example', 'en'), 'She has gone home.', '只出现一次 went'),
            (('overview', 3, 'example', 'en'), 'He went home and she has gone home.', '只出现一次 gone'),
            (('overview', 4, 'ipa'), '/going/', '美式音标'),
            (('extensions', 0, 'examples', 0, 'zh'), '', '进阶拓展'),
            (('observe', 'examples', 0, 'photo'), 'unknown', '引用的照片不存在'),
            (('demo', 'options', 1, 'before'), 'They ', '同一主语和句尾'),
            (('routes', 0, 'compare', 1, 'en'), 'go home', '两个不同的英文说法'),
            (('notes', 0, 'compare', 0, 'zh'), '', '中文解释'),
            (('reading', 'quotes', 0, 'en'), '中英混排', '课文对照'),
        ]:
            broken = copy.deepcopy(data)
            target = broken
            for key in keys[:-1]:
                target = target[key]
            target[keys[-1]] = value
            with self.subTest(keys=keys), self.assertRaisesMessage(ImproperlyConfigured, message):
                go.prepare_topic(broken)

    def test_content_validation_rejects_broken_contrast_and_sentences(self):
        data = json.loads(go.DATA_PATH.read_text(encoding='utf-8'))
        broken = copy.deepcopy(data)
        broken['demo']['pairs'][0]['visit']['en'] = 'go to school'
        with self.assertRaisesMessage(ImproperlyConfigured, '两列应为 go to school 和 go to the school'):
            go.prepare_topic(broken)
        broken = copy.deepcopy(data)
        broken['demo']['options'][0]['word'] = 'go to the school'
        with self.assertRaisesMessage(ImproperlyConfigured, '「我去上学」不加 the'):
            go.prepare_topic(broken)
        broken = copy.deepcopy(data)
        broken['routes'][2]['examples'][0]['word'] = 'the park'
        with self.assertRaisesMessage(ImproperlyConfigured, 'place 第 1 句高亮的不是 go 的说法'):
            go.prepare_topic(broken)
        broken = copy.deepcopy(data)
        broken['routes'][1]['examples'][0].update(before='I go to school at seven. ')
        with self.assertRaisesMessage(ImproperlyConfigured, 'purpose 第 1 句的例句或目标词有误'):
            go.prepare_topic(broken)
        broken = copy.deepcopy(data)
        broken['routes'][0], broken['routes'][1] = broken['routes'][1], broken['routes'][0]
        with self.assertRaisesMessage(ImproperlyConfigured, '六条路的 ID 或顺序不对'):
            go.prepare_topic(broken)
        broken = copy.deepcopy(data)
        broken['routes'].pop()
        with self.assertRaisesMessage(ImproperlyConfigured, '路线图 缺内容'):
            go.prepare_topic(broken)
        broken = copy.deepcopy(data)
        broken['notes'][1]['link']['route'] = 'no-such-page'
        with self.assertRaisesMessage(ImproperlyConfigured, '提醒「going-to」的路由不存在'):
            go.prepare_topic(broken)


class GoEntryTests(TestCase):
    def test_topic_is_linked_from_english_home_and_grammar(self):
        link = f'href="{reverse("english-go")}"'
        assert_home_contains(self, link, area='english')
        self.assertContains(self.client.get(reverse('grammar')), link, count=1)
        # 冠词章页也交接到本专题。
        self.assertContains(self.client.get(reverse('grammar'), {'chapter': 'articles'}), link, count=1)
