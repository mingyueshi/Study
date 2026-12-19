import copy
import json

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from . import go


class GoContentTests(SimpleTestCase):
    def test_topic_renders_sentences_and_honours_deep_links(self):
        url = reverse('english-go')
        response = self.client.get(url)
        self.assertContains(response, 'go 出门指南')
        self.assertContains(response, '返回英语语法', count=1)
        self.assertContains(response, 'data-sidebar-layout=".go-sidebar"')
        self.assertEqual([route['id'] for route in response.context['routes']], list(go.ROUTE_IDS))
        # 三句观察、两种说法、对照表六格、四个常用说法、六条路各三句，都能整句点读。
        self.assertContains(response, 'data-go-say=', count=33)
        # 妈妈去学校那句在观察和演示里各出现一次。
        self.assertContains(response, 'data-go-say="Mum goes to the school at four."', count=2)
        self.assertContains(response, 'data-go-say="go to the school"', count=1)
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
        self.assertContains(self.client.get(reverse('home'), {'area': 'english'}), link)
        self.assertContains(self.client.get(reverse('grammar')), link, count=1)
        # 冠词章页也交接到本专题。
        self.assertContains(self.client.get(reverse('grammar'), {'chapter': 'articles'}), link, count=1)
