"""世界文化遗产专题测试：数据契约、页面零写入、双轨记录与总览接线。"""
import json
import re
from pathlib import Path
from unittest import mock
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse, NoReverseMatch

from . import heritage

CIV_DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'history-timeline' / 'civilizations-data.js'


def extract_civ_ids():
    text = CIV_DATA_PATH.read_text(encoding='utf-8')
    # 8 个文明站是 6 空格缩进的顶层 "id"，站点内小节是 8 空格缩进，可按缩进区分。
    return set(re.findall(r'^ {6}"id": "([a-z0-9-]+)",$', text, re.MULTILINE))


class HeritageDataTests(TestCase):
    """数据契约：加载即校验，坏数据拒绝上线。"""

    def test_load_and_counts(self):
        data = heritage.load_data()
        sites = data['sites']
        self.assertGreaterEqual(len(sites), heritage.MIN_SITES)
        self.assertGreaterEqual(len(data['about']), 3)
        self.assertEqual(len({site['id'] for site in sites}), len(sites))
        china = [site for site in sites if site['country'] == '中国']
        self.assertGreaterEqual(len(china), 55)
        self.assertGreaterEqual(heritage.quiz_pool().__len__(), heritage.MIN_FEATURED)

    def test_validate_rejects_bad_id(self):
        data = json.loads(json.dumps(heritage.load_data(), ensure_ascii=False))
        data['sites'][0]['id'] = 'bad id!'
        with self.assertRaises(Exception):
            heritage.validate(data)

    def test_validate_rejects_out_of_china_coord(self):
        data = json.loads(json.dumps(heritage.load_data(), ensure_ascii=False))
        china = next(site for site in data['sites'] if site['country'] == '中国')
        china['lat'] = 10.0
        with self.assertRaises(Exception):
            heritage.validate(data)

    def test_validate_rejects_unknown_poetry_place(self):
        data = json.loads(json.dumps(heritage.load_data(), ensure_ascii=False))
        linked = next(site for site in data['sites'] if site.get('poetry_place'))
        linked['poetry_place'] = 'not-a-place'
        with self.assertRaises(Exception):
            heritage.validate(data)

    def test_validate_rejects_thin_featured(self):
        data = json.loads(json.dumps(heritage.load_data(), ensure_ascii=False))
        featured = next(site for site in data['sites'] if site['depth'] == 'featured')
        featured['points'] = featured['points'][:2]
        with self.assertRaises(Exception):
            heritage.validate(data)

    def test_validate_rejects_bad_image_url(self):
        data = json.loads(json.dumps(heritage.load_data(), ensure_ascii=False))
        data['sites'][0]['image'] = 'https://example.com/photo.jpg'
        with self.assertRaises(Exception):
            heritage.validate(data)

    def test_validate_rejects_thin_story(self):
        data = json.loads(json.dumps(heritage.load_data(), ensure_ascii=False))
        featured = next(site for site in data['sites'] if site['depth'] == 'featured')
        featured['story'] = featured['story'][:1]
        with self.assertRaises(Exception):
            heritage.validate(data)

    def test_validate_rejects_bad_timeline_row(self):
        data = json.loads(json.dumps(heritage.load_data(), ensure_ascii=False))
        featured = next(site for site in data['sites'] if site['depth'] == 'featured')
        featured['timeline'][0] = ['只有一格']
        with self.assertRaises(Exception):
            heritage.validate(data)

    def test_validate_rejects_unknown_resource_host(self):
        data = json.loads(json.dumps(heritage.load_data(), ensure_ascii=False))
        data['sites'][0]['resources'] = [{'label': '某站', 'url': 'https://example.com/x', 'note': '外部'}]
        with self.assertRaises(Exception):
            heritage.validate(data)

    def test_resources_contract(self):
        """每处遗产都有延伸资料：首条为维基百科词条，其余逐条在白名单内。"""
        for site in heritage.load_data()['sites']:
            resources = site.get('resources')
            self.assertTrue(resources and 1 <= len(resources) <= heritage.MAX_RESOURCES, site['id'])
            self.assertIn('zh.wikipedia.org', resources[0]['url'], site['id'])
            for item in resources:
                self.assertTrue(item['label'] and item['note'], site['id'])

    def test_featured_resources_two_or_more(self):
        """深读卡至少两条延伸资料：维基词条之外还有官网或图库分类。"""
        for site in heritage.load_data()['sites']:
            if site['depth'] == 'featured':
                self.assertGreaterEqual(len(site.get('resources', [])), 2, site['id'])

    def test_gallery_scale_and_unique_srcs(self):
        """图库规模：featured ≥6 张、brief ≥4 张（组合遗产难凑图的下限），图源不重复。"""
        for site in heritage.load_data()['sites']:
            srcs = [item['src'] for item in site['images']]
            self.assertEqual(len(srcs), len(set(srcs)), site['id'])
            floor = 6 if site['depth'] == 'featured' else 4
            self.assertGreaterEqual(len(srcs), floor, site['id'])

    def test_featured_have_images_and_stories(self):
        for site in heritage.load_data()['sites']:
            self.assertTrue(site.get('image', '').startswith('https://whc.unesco.org/uploads/sites/'), site['id'])
            if site['depth'] == 'featured':
                self.assertGreaterEqual(len(site.get('story', [])), 2, site['id'])
                self.assertGreaterEqual(len(site.get('facts', [])), 3, site['id'])
                self.assertGreaterEqual(len(site.get('timeline', [])), 3, site['id'])
                self.assertTrue(site.get('question') and site.get('answer'), site['id'])

    def test_civ_links_match_civilizations_data(self):
        civ_ids = extract_civ_ids()
        self.assertTrue({'egypt', 'mesopotamia', 'arab-islamic'} <= civ_ids)
        for site in heritage.load_data()['sites']:
            if site.get('civ'):
                self.assertIn(site['civ'], civ_ids, site['id'])

    def test_site_ids_unique_and_neighbours_cycle(self):
        order = [site['id'] for site in heritage.ordered_sites()]
        self.assertEqual(len(order), len(set(order)))
        head, tail = heritage.neighbour_ids(order[0])
        self.assertEqual(head, order[-1])
        self.assertEqual(tail, order[1])


class HeritagePageTests(TestCase):
    """名录与详情是纯只读浏览：GET 零写入、零会话。"""

    def setUp(self):
        self.client = Client()

    def test_index_renders_featured_and_brief(self):
        response = self.client.get(reverse('heritages'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '长城')
        self.assertContains(response, '深读卡')
        self.assertContains(response, '名录一览')

    def test_index_filters(self):
        response = self.client.get(reverse('heritages'), {'kind': 'nature', 'area': 'china'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '九寨沟')
        self.assertNotContains(response, '吉萨')
        # 未知取值一律忽略
        self.assertEqual(self.client.get(reverse('heritages'), {'kind': 'nope'}).status_code, 200)

    def test_site_detail_and_deep_links(self):
        response = self.client.get(reverse('heritages-site', args=['great-wall']))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '看点')
        self.assertContains(response, '讲解')
        self.assertContains(response, '数字与事实')
        self.assertContains(response, '时间线')
        self.assertContains(response, '停下来想一想')
        self.assertContains(response, '在地球仪上看它')
        self.assertContains(response, '附近的遗产')
        self.assertContains(response, '北纬 40.4')
        self.assertContains(response, 'whc.unesco.org/uploads/sites/site_438.jpg')
        self.assertContains(response, '需联网')
        # 图库跳过与主图重复的首条，多影像以「更多影像」区块呈现
        self.assertContains(response, '更多影像')
        gallery = [item for item in heritage.site_index()['great-wall']['images']
                   if item['src'] != heritage.site_index()['great-wall']['image']]
        for item in gallery:
            self.assertContains(response, item['src'])
        self.assertContains(response, '延伸资料')
        self.assertEqual(self.client.get(reverse('heritages-site', args=['no-such-site'])).status_code, 404)

    def test_index_never_creates_session(self):
        self.client.get(reverse('heritages'))
        self.assertNotIn('heritages_guest', self.client.session)

    def test_home_card_exists(self):
        from catalog.entry_registry import SPECIAL_ENTRIES

        self.assertIn('heritages', {entry['route'] for entry in SPECIAL_ENTRIES})


class GlobePageTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_globe_renders_data_and_vendor_tokens(self):
        response = self.client.get(reverse('heritages-globe'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'heritage-globe-data')
        self.assertContains(response, 'three-map.js?v=')
        self.assertContains(response, 'world-geo.js?v=')

    def test_globe_data_count(self):
        response = self.client.get(reverse('heritages-globe'))
        self.assertGreaterEqual(len(response.context['sites']), heritage.MIN_SITES)


class QuizTests(TestCase):
    """竞猜：上报按题池复核重算，对错都记；游客键只在 POST 生成。"""

    def setUp(self):
        self.client = Client(HTTP_X_TOPIC_OWNER='guest')
        self.pool_ids = sorted(heritage.quiz_pool_ids())
        self.options = self.pool_ids[:4]
        self.site = self.options[0]

    def post_report(self, payload):
        payload = {'attempt_id': str(uuid4()), **payload}
        return self.client.post(reverse('heritages-report'), data=json.dumps(payload),
                                content_type='application/json')

    def test_report_correct_and_wrong(self):
        from .models import HeritageAnswer

        response = self.post_report({'site': self.site, 'chosen': self.site, 'options': self.options})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['ok'])
        response = self.post_report({'site': self.site, 'chosen': self.options[1], 'options': self.options})
        self.assertEqual(response.status_code, 200)
        answers = HeritageAnswer.objects.order_by('pk')
        self.assertEqual([answer.correct for answer in answers], [True, False])
        self.assertEqual(answers[0].guest_key, answers[1].guest_key)

    def test_report_rejects_fake_site_and_missing_option(self):
        response = self.post_report({'site': 'not-a-site', 'chosen': 'not-a-site', 'options': self.options})
        self.assertEqual(response.status_code, 400)
        response = self.post_report({'site': self.site, 'chosen': self.site,
                                     'options': [self.options[0], self.options[1], self.options[2], 'not-a-site']})
        self.assertEqual(response.status_code, 400)
        response = self.post_report({'site': self.site, 'chosen': self.site, 'options': self.options[:3]})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.post(reverse('heritages-report'), data='not json',
                                          content_type='application/json').status_code, 400)

    def test_report_never_runs_on_get(self):
        from .models import HeritageAnswer

        self.client.get(reverse('heritages-quiz'))
        self.assertEqual(HeritageAnswer.objects.count(), 0)

    def test_quiz_page_counts_for_guest_after_report(self):
        self.post_report({'site': self.site, 'chosen': self.site, 'options': self.options})
        response = self.client.get(reverse('heritages-quiz'))
        self.assertEqual(response.context['asked'], 1)
        self.assertEqual(response.context['correct'], 1)

    def test_user_track_separate_from_guest(self):
        from .models import HeritageAnswer

        self.post_report({'site': self.site, 'chosen': self.site, 'options': self.options})
        guest_key = HeritageAnswer.objects.get().guest_key
        user = get_user_model().objects.create_user(username='kid', password='pw-123456')
        self.client.force_login(user)
        self.client.defaults['HTTP_X_TOPIC_OWNER'] = f'user-{user.pk}'
        self.post_report({'site': self.site, 'chosen': self.options[1], 'options': self.options})
        self.assertEqual(HeritageAnswer.objects.filter(user=user).count(), 1)
        self.assertEqual(HeritageAnswer.objects.filter(user=user).get().guest_key, '')
        self.assertEqual(HeritageAnswer.objects.exclude(user=user).get().guest_key, guest_key)

    def test_incentives_awarded_on_correct(self):
        user = get_user_model().objects.create_user(username='kid2', password='pw-123456')
        self.client.force_login(user)
        self.client.defaults['HTTP_X_TOPIC_OWNER'] = f'user-{user.pk}'
        with mock.patch('incentives.services.record_event') as record_event, \
                mock.patch('incentives.services.take_awards', return_value=[]) as take_awards:
            self.post_report({'site': self.site, 'chosen': self.site, 'options': self.options})
            record_event.assert_called_once()
            self.assertEqual(record_event.call_args.args[1], 'heritage_correct')
            take_awards.assert_called_once()

    def test_records_adapters(self):
        from .records import learning_summary, recent

        self.post_report({'site': self.site, 'chosen': self.site, 'options': self.options})
        user = get_user_model().objects.create_user(username='kid3', password='pw-123456')
        self.client.force_login(user)
        self.client.defaults['HTTP_X_TOPIC_OWNER'] = f'user-{user.pk}'
        self.post_report({'site': self.site, 'chosen': self.site, 'options': self.options})
        summary = learning_summary(user)
        self.assertEqual(summary, {'asked': 1, 'correct': 1, 'week': 1})
        rows = recent(user)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['title'], heritage.site_index()[self.site]['name'])


class DigestWiringTests(TestCase):
    """「我的学习」总览与游客保留接线。"""

    def test_digest_card_appears(self):
        from catalog.learning_digest import learning_digest

        user = get_user_model().objects.create_user(username='kid4', password='pw-123456')
        keys = [card['key'] for card in learning_digest(user)['areas']]
        self.assertIn('heritages', keys)

    def test_merged_recent_includes_heritage_rows(self):
        from catalog.learning_digest import merged_recent
        from .models import HeritageAnswer

        user = get_user_model().objects.create_user(username='kid5', password='pw-123456')
        HeritageAnswer.objects.create(user=user, site='great-wall', chosen='great-wall', correct=True)
        rows = merged_recent(user)
        self.assertTrue(any(row['note'].startswith('猜遗产') for row in rows))

    def test_guest_retention_covers_heritage(self):
        from accounts.guest_retention import GUEST_MODELS

        self.assertIn('HeritageAnswer', {model.__name__ for model in GUEST_MODELS})

    def test_urls_names_reverse(self):
        for name in ('heritages', 'heritages-site', 'heritages-globe', 'heritages-quiz', 'heritages-report'):
            reverse(name, args=['great-wall'] if name == 'heritages-site' else None)


class UrlsRegressionTest(TestCase):
    """首页与既有页面不受新路由影响。"""

    def setUp(self):
        self.client = Client()

    def test_home_still_ok(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '世界文化遗产')

    def test_civilizations_page_still_ok(self):
        response = self.client.get('/history/timeline/civilizations.html')
        self.assertEqual(response.status_code, 200)
