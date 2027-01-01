from datetime import date, timedelta
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import TreeReviewAttempt, TreeStudyVisit
from .tree_growth import question_index
from .tree_mastery import usage_pairs
from .tree_review import by_id


class TreeGrowthTests(TestCase):
    today = date(2028, 3, 3)  # 两段七日跨过闰日。
    url = '/words/tree/growth/'

    @classmethod
    def setUpTestData(cls):
        cls.child = get_user_model().objects.create_user('growth-one')
        cls.other = get_user_model().objects.create_user('growth-two')

    def setUp(self):
        self.client.force_login(self.child)
        localdate = patch('words.tree_growth.timezone.localdate', return_value=self.today)
        localdate.start()
        self.addCleanup(localdate.stop)

    def attempt(self, qid, outcome, days=0, user=None, hint_source=''):
        day = self.today - timedelta(days=days)
        return TreeReviewAttempt.objects.create(user=user or self.child, event_id=uuid4(), question_id=qid,
                                                outcome=outcome, hint_source=hint_source, day=day, step=0,
                                                due=day + timedelta(days=1), fingerprint='private-test-marker')

    def visit(self, root, reference, days=0, user=None):
        TreeStudyVisit.objects.create(user=user or self.child, root=root, reference=reference,
                                      day=self.today - timedelta(days=days))

    def test_login_and_entry_points_gets_are_read_only(self):
        self.assertEqual(reverse('words-tree-growth'), self.url)
        for url in [reverse('my-learning'), '/words/tree/', '/words/tree/?root=practice']:
            self.assertContains(self.client.get(url), f'href="{self.url}"')
        page = self.client.get(self.url)
        self.assertIn('no-store', page['Cache-Control'])
        self.assertNotContains(page, 'data-tree-visit')
        self.assertContains(page, '暂无作答')
        self.assertIsNone(page.context['change'])
        self.assertIsNone(page.context['current']['rate'])
        self.assertEqual(page.context['tried'], 0)
        self.assertEqual(page.context['families']['new'], 100)
        self.assertEqual(page.context['suggestions'][0]['link']['id'], 'form-carefully')
        self.assertEqual(self.client.post(self.url).status_code, 405)
        self.client.logout()
        redirect = self.client.get(self.url)
        self.assertEqual(redirect.status_code, 302)
        self.assertIn('next=' + self.url, redirect.url)
        self.assertFalse(TreeReviewAttempt.objects.exists() or TreeStudyVisit.objects.exists())

    def test_device_shown_hints_are_counted_apart_without_changing_rates(self):
        self.attempt('spell-train', 'help', hint_source='speech')
        self.attempt('spell-cat', 'solo')
        self.attempt('spell-write', 'help', days=10, hint_source='speech')
        self.attempt('spell-sun', 'help', days=10, hint_source='click')
        with self.assertNumQueries(7):
            page = self.client.get(self.url)
        self.assertEqual((page.context['current']['aided'], page.context['previous']['aided']), (1, 1))
        self.assertEqual((page.context['current']['rate'], page.context['previous']['rate']), (50, 0))
        self.assertEqual(page.context['day_aided'], 1)
        self.assertContains(page, '最近 7 天有 1 次作答是在设备无法朗读')
        self.assertContains(page, '因无法朗读看提示 1 次')
        earlier = self.client.get(self.url, {'day': (self.today - timedelta(days=10)).isoformat()})
        # 日历只切换当天明细，近期对比和它的说明仍以今天为终点。
        self.assertEqual(earlier.context['day_aided'], 1)
        self.assertContains(earlier, '最近 7 天有 1 次作答是在设备无法朗读')
        self.client.force_login(self.other)
        page = self.client.get(self.url)
        self.assertEqual(page.context['current']['aided'], 0)
        self.assertNotContains(page, '无法朗读')

    def test_calendar_history_privacy_and_unknown_content(self):
        self.visit('lab', 'know', days=3)
        self.visit('family', 'know', days=3)
        self.visit('family', 'retired', days=3)
        self.visit('lab', 'invent', days=3, user=self.other)
        self.attempt('form-planning', 'miss', 3)
        self.attempt('form-planning', 'solo', 3)
        self.attempt('form-writer', 'help', 3)
        self.attempt('retired', 'solo', 3)
        self.attempt('context-raincoat', 'solo', 3, user=self.other)
        self.attempt('context-woodpecker', 'miss', 3, user=self.other)
        page = self.client.get(self.url, {'day': '2028-02-29', 'user': self.other.pk})
        data = page.context
        self.assertEqual([item['label'] for item in data['lessons']], ['构词实验室 · know', '单词家谱 · know'])
        self.assertEqual(data['day_count'], 3)
        self.assertEqual(data['day_solo'], 1)
        self.assertEqual([item['id'] for item in data['exercises']], ['form-writer', 'form-planning'])
        self.assertEqual((data['exercises'][1]['miss'], data['exercises'][1]['solo']), (1, 1))
        leap = [item for item in data['days'] if item['date'] == date(2028, 2, 29)][0]
        self.assertEqual((leap['views'], leap['total']), (2, 3))
        self.assertEqual(data['next_month'], date(2028, 3, 1))
        self.assertEqual(data['prev_month'], date(2028, 1, 31))
        # raincoat 也在家谱地图的公共词表里。检查私有作答、练习链接和词表外的另一道题。
        self.assertNotIn(('raincoat', ''), data['mastery']['words'])
        self.assertNotContains(page, 'context-raincoat')
        self.assertNotContains(page, 'woodpecker')
        self.assertNotContains(page, 'private-test-marker')
        self.assertEqual(data['families']['seen'], 1)
        self.assertEqual(data['families']['practised'], 2)
        self.assertEqual(data['suggestions'][0]['link']['id'], 'form-writer')
        self.assertIn('举一反三', [s['title'] for s in data['suggestions']])
        self.assertEqual(data['suggestions'][-1]['title'], 'know 家谱')
        for value in ('2028-02-30', '2028-03-04', '9999-12-31', '0001-01-01', 'x'):
            self.assertEqual(self.client.get(self.url, {'day': value}).context['day'], self.today)

    def test_week_boundaries_include_all_submissions_and_compare_like_periods(self):
        self.attempt('form-planning', 'solo', 14)
        self.attempt('form-planning', 'miss', 13)
        self.attempt('form-planning', 'solo', 7)
        self.attempt('form-planning', 'help', 6)
        for _ in range(11):
            self.attempt('form-planning', 'solo')
        self.attempt('form-planning', 'miss', -1)
        data = self.client.get(self.url, {'day': '2027-12-31'}).context
        self.assertEqual((data['previous']['total'], data['previous']['rate']), (2, 50))
        self.assertEqual((data['current']['total'], data['current']['rate']), (12, 91.7))
        self.assertEqual(data['change'], 41.7)
        self.assertEqual(data['tried'], 1)
        self.assertEqual(data['day_count'], 0)
        self.assertEqual((data['error_count'], data['independent']), (1, 1))
        skill, = data['skills']
        self.assertEqual((skill['state'], skill['total'], skill['solo'], skill['help'], skill['miss']),
                         ('solo', 14, 12, 1, 1))

    def test_mistake_outcomes_and_recommendations_follow_latest_evidence(self):
        self.attempt('picture-sunflower', 'miss', 21)
        self.attempt('picture-sunflower', 'help')
        self.attempt('apply-invention', 'miss')
        self.attempt('form-inventor', 'solo')
        self.visit('family', 'invent')
        self.visit('lab', 'invent')
        data = self.client.get(self.url).context
        self.assertEqual([len(group['items']) for group in data['error_groups']], [1, 1, 0])
        self.assertEqual([s['link']['id'] for s in data['suggestions']][:2], ['apply-invention', 'picture-sunflower'])
        self.assertEqual(data['families']['practised'], 1)
        self.assertEqual(data['families']['seen'], 0)
        self.assertEqual(data['families']['new'], 99)
        for suggestion in data['suggestions']:
            link = suggestion['link']
            self.assertEqual(self.client.get(link['url']).context['sample_question']['id'], link['id'])
            self.assertEqual(self.client.get(link['lesson']).status_code, 200)
        self.attempt('picture-sunflower', 'solo')
        self.assertEqual(self.client.get(self.url).context['independent'], 1)
        self.attempt('picture-sunflower', 'miss')
        self.assertEqual(self.client.get(self.url).context['independent'], 0)

    def test_comparison_rounds_only_after_subtraction_and_prioritises_a_weak_skill_once(self):
        for outcome in ('solo', 'help', 'miss'):
            self.attempt('form-planning', outcome, 7)
        self.attempt('form-planning', 'solo')
        self.attempt('form-planning', 'solo')
        self.attempt('form-running', 'help')
        data = self.client.get(self.url).context
        self.assertEqual((data['previous']['rate'], data['current']['rate'], data['change']), (33.3, 66.7, 33.3))
        self.assertEqual([s['link']['id'] for s in data['suggestions'] if s['link']['skill'] == 'double'],
                         ['form-running'])

    def test_browsing_is_not_practice_and_no_sample_is_not_a_zero_score(self):
        self.visit('family', 'know')
        self.visit('lab', 'know')
        self.visit('compound', 'sunflower')
        data = self.client.get(self.url).context
        self.assertEqual((data['tried'], data['families']['seen'], data['families']['practised']), (0, 1, 0))
        self.assertFalse(data['skills'])
        self.assertIsNone(data['current']['rate'])
        self.attempt('spell-train', 'miss')
        data = self.client.get(self.url).context
        self.assertEqual(data['current']['rate'], 0)
        self.assertEqual(data['families']['practised'], 0)
        self.assertIsNone(data['change'])
        self.attempt('apply-invention', 'solo', 7)
        self.assertContains(self.client.get(self.url), '下降 100 个百分点')

    def test_first_usage_waits_for_the_same_sense_after_independent_spelling(self):
        self.attempt('spell-train', 'help')
        self.attempt('usage-spelling-train', 'solo')
        self.attempt('spell-train', 'solo')
        self.attempt('usage-family-train', 'solo')
        self.attempt('usage-spelling-train', 'solo', user=self.other)
        self.attempt('usage-spelling-train', 'solo', days=-1)
        page = self.client.get(self.url)
        self.assertEqual(page.context['first_usage'], {'solo': 0, 'total': 0, 'rate': None})
        self.assertContains(page, '完成首次换句后显示独立答对率')
        self.assertNotContains(page, '首次换句独立答对率 0%')
        self.attempt('usage-spelling-train', 'miss')
        self.attempt('usage-spelling-train', 'solo')
        page = self.client.get(self.url)
        self.assertEqual(page.context['first_usage'], {'solo': 0, 'total': 1, 'rate': 0})
        self.assertContains(page, '首次换句独立答对率 0% · 0 / 1 个词义')
        self.client.force_login(self.other)
        self.assertIsNone(self.client.get(self.url).context['first_usage']['rate'])

    def test_first_usage_merges_spelling_entries_and_ignores_retries_and_calendar(self):
        words = [('feet', 'transfer', 'spell', 'help'), ('sang', 'spell', 'transfer', 'solo')]
        for word, first, second, outcome in words:
            use = f'usage-spelling-{word}'
            self.attempt(use, 'miss', 40)
            self.attempt(f'{first}-{word}', 'solo', 40)
            self.attempt(use, outcome, 40)
            self.attempt(f'{second}-{word}', 'solo', 1)
            self.attempt(use, 'miss' if outcome == 'solo' else 'solo')
        self.attempt('spell-cat', 'solo', 32)
        self.attempt('usage-spelling-cat', 'miss', 31)
        self.attempt('usage-spelling-cat', 'solo')
        self.attempt('spell-cat', 'help')
        for day in [self.today, self.today - timedelta(days=90)]:
            page = self.client.get(self.url, {'day': day.isoformat()})
            self.assertEqual(page.context['first_usage'], {'solo': 1, 'total': 3, 'rate': 33.3})
            self.assertContains(page, '首次换句独立答对率 33.3% · 1 / 3 个词义')
            self.assertEqual(page.context['suggestions'][0]['link']['id'], 'usage-spelling-sang')

    def test_first_usage_uses_one_batch_for_every_previously_seen_sentence(self):
        pairs = usage_pairs(question_index()[0])
        targets = sorted({link['id'] for link in pairs.values()})
        self.assertEqual((len(pairs), len(targets)), (806, 804))
        TreeReviewAttempt.objects.bulk_create([
            TreeReviewAttempt(user=self.child, event_id=uuid4(), day=self.today, step=0, due=self.today,
                              question_id=qid, outcome=outcome, fingerprint='test')
            for ids, outcome in [(targets, 'miss'), (pairs, 'solo'), (targets, 'solo')] for qid in ids
        ])
        with self.assertNumQueries(8):
            page = self.client.get(self.url)
        self.assertEqual(page.context['first_usage'], {'solo': 804, 'total': 804, 'rate': 100})

    def test_every_question_can_be_displayed_without_per_question_queries(self):
        links, families, transfers = question_index()
        self.assertEqual((len(links), len(families), len(transfers)), (3000, 100, 258))
        self.assertIn('transfer-running', families['run'])
        TreeReviewAttempt.objects.bulk_create([
            TreeReviewAttempt(user=self.child, event_id=uuid4(), day=self.today, step=0, due=self.today,
                              question_id=qid, outcome='miss', fingerprint='not-exposed')
            for qid in by_id()
        ])
        with self.assertNumQueries(7):
            page = self.client.get(self.url)
        self.assertEqual(page.context['families']['practised'], 100)
        self.assertEqual(len(page.context['skills']), 24)
        self.assertEqual(page.context['error_count'], 3000)
        self.assertEqual(page.context['day_count'], 3000)
        self.assertContains(page, 'data-state="practised"', count=100)
