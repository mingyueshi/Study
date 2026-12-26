from datetime import date, timedelta
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import TreeReviewAttempt, TreeStudyVisit
from .tree_mastery import MAPS, map_units
from .tree_review import by_id


class WordMasteryTests(TestCase):
    today = date(2028, 3, 3)  # 周五，周一为 2 月 28 日
    url = '/words/tree/growth/'
    practice = '/words/tree/?root=practice&plan=personal'

    @classmethod
    def setUpTestData(cls):
        cls.child = get_user_model().objects.create_user('map-one')
        cls.other = get_user_model().objects.create_user('map-two')

    def setUp(self):
        self.client.force_login(self.child)
        localdate = patch('words.tree_growth.timezone.localdate', return_value=self.today)
        localdate.start()
        self.addCleanup(localdate.stop)

    def attempt(self, qid, outcome, days=0, user=None):
        day = self.today - timedelta(days=days)
        TreeReviewAttempt.objects.create(user=user or self.child, event_id=uuid4(), question_id=qid,
                                         outcome=outcome, day=day, step=0, due=day + timedelta(days=1),
                                         fingerprint='test')

    def report(self):
        return self.client.get(self.url).context['mastery']

    def test_map_counts_links_and_unknown_selection(self):
        for root, size, count in [('family', 100, 614), ('morphology', 105, 525), ('spelling', 80, 400)]:
            units = map_units(root)
            self.assertEqual(len(units), size)
            self.assertEqual(sum(len(unit['cards']) for unit in units.values()), count)
            unit = list(units)[-1]
            page = self.client.get(self.url, {'unit': unit, 'map': root})
            data = page.context['word_map']
            self.assertEqual((data['selected']['id'], data['verified']), (unit, 0))
            self.assertFalse(data['selected']['seen'])
            for card in data['details']:
                query = parse_qs(urlsplit(card['lesson']).query)
                self.assertEqual(query['root'], [root])
                self.assertTrue(query.get('entry', [''])[0].endswith('-' + card['word'])
                                if root == 'morphology' else query['word'] == [card['word']])
                self.assertNotIn('badges', card)
                self.assertEqual(self.client.get(card['lesson']).status_code, 200)
        page = self.client.get(self.url, {'map': 'other', 'unit': 'missing'})
        self.assertEqual(page.context['word_map']['root'], 'family')
        self.assertContains(page, '待验证')
        self.assertFalse(TreeStudyVisit.objects.exists() or TreeReviewAttempt.objects.exists())

    def test_views_and_senses_do_not_add_unearned_badges(self):
        TreeStudyVisit.objects.create(user=self.child, day=self.today, root='lab', reference='train')
        TreeStudyVisit.objects.create(user=self.other, day=self.today, root='spelling', reference='spelling-ain')
        self.attempt('spell-train', 'solo')
        family = self.client.get(self.url, {'map': 'family', 'unit': 'train'}).context['word_map']
        self.assertTrue(family['selected']['seen'])
        self.assertEqual(family['selected']['verified'], 0)
        self.assertFalse(any(c['exercise'] for c in family['details'] if c['word'] == 'train'))
        spelling = self.client.get(self.url, {'map': 'spelling', 'unit': 'spelling-ain'}).context['word_map']
        self.assertFalse(spelling['selected']['seen'])
        self.assertEqual(spelling['selected']['verified'], 1)
        self.assertEqual(next(c['badges'] for c in spelling['details'] if c['word'] == 'train'), ['会拼写'])
        self.assertEqual(len(MAPS), 3)

    def test_only_independent_tasks_give_matching_evidence(self):
        for qid in ['correct-running', 'build-happiness', 'picture-sunflower', 'transfer-hat',
                    'transfer-kindness', 'transfer-moonlight', 'reading-strength', 'form-writer']:
            self.attempt(qid, 'solo')
        self.attempt('fill-careless', 'help')
        report = self.report()
        words = report['words']
        for word in ['running', 'happiness', 'sunflower', 'careless']:
            self.assertEqual(words[word, '']['badges'], [])
        self.assertEqual(words['hat', '']['badges'], ['会拼写'])
        for word in ['kindness', 'strength']:
            self.assertEqual(words[word, '']['badges'], ['会拼写', '会运用'])
        for word in ['writer', 'moonlight']:
            self.assertEqual(words[word, '']['badges'], ['会辨认'])
        self.assertEqual({r['link']['word'] for r in report['new']}, {'kindness', 'strength', 'hat'})

    def test_retention_needs_seven_days_on_one_question_since_interruption(self):
        for qid in ('spell-cat', 'form-running', 'spell-write', 'form-writer'):
            self.attempt(qid, 'solo', 30)
        self.attempt('form-running', 'miss', 7)
        self.attempt('form-running', 'solo', 7)
        self.attempt('spell-write', 'help', 6)
        self.attempt('spell-write', 'solo', 6)
        self.attempt('form-writer', 'solo', 10, user=self.other)
        self.attempt('reading-writer', 'solo')
        self.attempt('form-writer', 'solo', -1)
        self.assertNotIn('记得牢', self.report()['words']['writer', '']['badges'])
        for _ in range(12):
            for qid in ('spell-cat', 'form-running', 'spell-write'):
                self.attempt(qid, 'solo')
        words = self.report()['words']
        self.assertIn('记得牢', words['cat', '']['badges'])
        self.assertIn('记得牢', words['running', '']['badges'])
        self.assertNotIn('记得牢', words['write', '']['badges'])
        self.attempt('form-running', 'help')
        self.attempt('form-running', 'solo')
        self.assertEqual(self.report()['words']['running', '']['badges'], ['会辨认'])

    def test_week_first_written_word_once_latest_result_and_calendar_day(self):
        self.attempt('reading-stronger', 'solo', 5)
        self.attempt('fill-stronger', 'solo', 4)
        self.attempt('spell-write', 'help', 5)
        self.attempt('spell-write', 'solo', 4)
        self.attempt('spell-write', 'solo', 2)
        self.attempt('reading-strength', 'solo', 1)
        self.attempt('reading-strength', 'miss')
        self.attempt('spell-cat', 'solo', -1)
        data = self.client.get(self.url, {'day': '2027-12-01'}).context['mastery']
        self.assertEqual(data['monday'], date(2028, 2, 28))
        self.assertEqual([(item['link']['word'], item['first_solo']) for item in data['new']],
                         [('write', date(2028, 2, 28))])
        self.attempt('reading-strength', 'solo')
        self.assertEqual([item['link']['word'] for item in self.report()['new']], ['strength', 'write'])

    def test_forgetting_writing_gap_and_direct_plan_follow_the_last_answer(self):
        self.attempt('spell-cat', 'solo', 2)
        self.attempt('spell-cat', 'miss', 1)
        self.attempt('form-running', 'solo')
        self.attempt('form-running', 'miss')
        self.attempt('homophone-write', 'solo')
        self.attempt('form-writer', 'solo')
        self.attempt('reading-writer', 'help')
        self.attempt('apply-strength', 'solo')
        self.attempt('reading-strength', 'miss')
        self.attempt('spell-train', 'miss', user=self.other)
        data = self.report()
        self.assertEqual([r['link']['word'] for r in data['forgotten']], ['cat'])
        self.assertEqual([r['link']['word'] for r in data['gaps']], ['strength', 'writer'])
        self.assertEqual([r['link']['word'] for r in data['pending']], ['write'])
        ids = [r['link']['id'] for r in data['plan']]
        self.assertEqual(ids, ['spell-cat', 'reading-strength', 'reading-writer', 'form-running', 'spell-write'])
        page = self.client.get(self.practice + '&question=spell-train&kind=reading&user=' + str(self.other.pk))
        self.assertEqual(page.context['personal'], ids)
        self.assertEqual(page.context['sample_question']['id'], 'spell-cat')
        self.assertEqual(page.context['next_question']['id'], 'reading-strength')
        self.assertEqual(self.client.get(self.practice + '&question=reading-writer').context['next_question']['id'],
                         'form-running')
        self.assertContains(page, 'id="tree-personal"')
        self.assertIn('no-store', page['Cache-Control'])
        self.assertIsNone(self.client.get('/words/tree/?root=practice').context['personal'])
        for qid in ids:
            self.attempt(qid, 'solo')
        # 原来选错的 running 改对后，下一轮可以验证书写。
        self.assertEqual(self.client.get(self.practice).context['personal'], ['reading-running'])
        self.attempt('reading-running', 'solo')
        data = self.report()
        self.assertFalse(data['forgotten'] or data['gaps'] or data['pending'] or data['plan'])
        self.assertRedirects(self.client.get(self.practice), self.url + '#personal', fetch_redirect_response=False)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.practice).context['personal'], ['spell-train'])
        self.client.logout()
        self.assertIn('next=', self.client.get(self.practice).url)

    def test_review_cap_deduplication_and_retest(self):
        self.attempt('spell-write', 'solo', 7)
        self.attempt('spell-cat', 'solo', 6)
        self.assertEqual([r['link']['id'] for r in self.report()['plan']], ['spell-write'])
        for qid in [key for key in by_id() if key.startswith('form-')][:12]:
            self.attempt(qid, 'miss')
        self.attempt('form-running', 'miss')
        self.attempt('transfer-running', 'miss')
        ids = self.client.get(self.practice).context['personal']
        self.assertEqual(len(ids), 10)
        self.assertEqual(len({by_id()[qid]['word'] for qid in ids}), 10)
        self.assertEqual(ids[0], 'transfer-running')

    def test_transfer_submission_and_plan_are_separate_from_today(self):
        for qid in ('transfer-hat', 'transfer-kindness'):
            for answer, hinted, expected in [('incorrect', False, 'miss'), (by_id()[qid]['answer'], True, 'help'),
                                             ('  ' + by_id()[qid]['answer'].upper(), False, 'solo')]:
                data = {'owner': f'user-{self.child.pk}', 'event_id': uuid4().hex, 'question_id': qid,
                        'answer': answer, 'hinted': hinted, 'daily_size': 0}
                response = self.client.post(reverse('words-tree-attempt'), data, content_type='application/json')
                self.assertEqual(response.json()['outcome'], expected)
                self.assertEqual(bool(self.report()['plan']), expected != 'solo')
        self.assertFalse(TreeReviewAttempt.objects.exclude(daily_size=0).exists())
