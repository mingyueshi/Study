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
        self.assertContains(page, '可练，尚未作答')
        self.assertFalse(TreeStudyVisit.objects.exists() or TreeReviewAttempt.objects.exists())

    def test_views_and_senses_do_not_add_unearned_badges(self):
        TreeStudyVisit.objects.create(user=self.child, day=self.today, root='lab', reference='train')
        TreeStudyVisit.objects.create(user=self.other, day=self.today, root='spelling', reference='spelling-ain')
        self.attempt('spell-train', 'solo')
        family = self.client.get(self.url, {'map': 'family', 'unit': 'train'}).context['word_map']
        self.assertTrue(family['selected']['seen'])
        self.assertEqual(family['selected']['verified'], 0)
        verb = next(c for c in family['details'] if c['word'] == 'train')
        self.assertEqual((verb['state'], verb['exercise']['id']), ('ready', 'usage-family-train'))
        self.assertEqual([r['link']['id'] for r in self.report()['usage']], ['usage-spelling-train'])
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
        # reading-writer 的词基是 write，不能在这一轮同时考 spell-write。
        self.assertEqual(ids, ['spell-cat', 'reading-strength', 'reading-writer', 'form-running'])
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
        # cat 改对后优先换句，running 和 write 再验证书写。
        self.assertEqual(self.client.get(self.practice).context['personal'],
                         ['usage-spelling-cat', 'reading-running', 'spell-write'])
        self.attempt('usage-spelling-cat', 'solo')
        self.attempt('reading-running', 'solo')
        self.attempt('spell-write', 'solo')
        data = self.report()
        self.assertFalse(data['forgotten'] or data['gaps'] or data['pending'])
        self.assertEqual([q['link']['id'] for q in data['plan']], ['usage-family-write'])
        self.attempt('usage-family-write', 'solo')
        self.assertFalse(self.report()['plan'])
        self.assertRedirects(self.client.get(self.practice), self.url + '#personal', fetch_redirect_response=False)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.practice).context['personal'], ['spell-train'])
        self.client.logout()
        self.assertIn('next=', self.client.get(self.practice).url)

    def test_review_cap_deduplication_and_retest(self):
        self.attempt('spell-write', 'solo', 7)
        self.attempt('spell-cat', 'solo', 6)
        self.assertEqual([r['link']['id'] for r in self.report()['plan']],
                         ['usage-spelling-cat', 'usage-family-write'])
        self.attempt('usage-spelling-cat', 'solo')
        for qid in [key for key in by_id() if key.startswith('form-')][:12]:
            self.attempt(qid, 'miss')
        self.attempt('form-running', 'miss')
        self.attempt('transfer-running', 'miss')
        ids = self.client.get(self.practice).context['personal']
        self.assertEqual(len(ids), 10)
        self.assertEqual(len({by_id()[qid]['word'] for qid in ids}), 10)
        # transfer-running 的讲解含有 write。先练语境，再补回刚才跳过的错题。
        self.assertEqual(ids[0], 'usage-family-write')
        self.assertNotIn('transfer-running', ids)
        self.attempt('usage-family-write', 'solo')
        self.assertEqual(self.client.get(self.practice).context['personal'][0], 'transfer-running')

    def test_spelling_prompts_usage_then_blind_retest_of_the_sentence(self):
        spell, use = 'spell-sun', 'usage-family-sun'
        self.attempt(spell, 'solo')
        page = self.client.get(self.url, {'map': 'family', 'unit': 'sun'})
        report = page.context['mastery']
        self.assertEqual([r['link']['id'] for r in report['plan']], [use])
        self.assertFalse(report['retest'])
        self.assertEqual(page.context['suggestions'][0]['link']['id'], use)
        card = next(c for c in page.context['word_map']['details'] if c['word'] == 'sun')
        self.assertEqual(card['badges'], ['会拼写'])
        self.assertEqual(card['challenge']['id'], use)
        self.assertContains(page, '换个句子试试')
        self.attempt(use, 'help')
        item = self.report()['usage'][0]
        self.assertEqual((item['spelled']['outcome'], item['applied']['outcome']), ('solo', 'help'))
        self.attempt(use, 'solo')
        self.attempt(spell, 'solo')
        report = self.report()
        self.assertFalse(report['usage'] or report['plan'])
        self.assertEqual([r['question_id'] for r in report['tomorrow']], [use])
        with patch('words.tree_growth.timezone.localdate', return_value=self.today + timedelta(days=1)):
            blind = self.client.get('/words/tree/?root=practice&plan=retest')
            self.assertEqual(blind.context['personal'], [use])
            self.attempt(use, 'solo', -1)
            report = self.report()
            self.assertFalse(report['retest'] or report['tomorrow'])
            self.assertEqual(report['words']['sun', '']['badges'], ['会拼写', '会运用'])
        self.assertFalse(TreeReviewAttempt.objects.exclude(daily_size=0).exists())

    def test_latest_sentence_groups_and_review_prioritise_an_older_miss(self):
        self.attempt('recall-armchair', 'solo', 5)
        self.attempt('usage-compound-armchair', 'miss', 4)
        self.attempt('spell-cat', 'solo', 3)
        self.attempt('usage-spelling-cat', 'help', 2)
        self.attempt('spell-sun', 'solo', 1)
        self.attempt('spell-train', 'solo', 1)
        self.attempt('usage-spelling-train', 'solo')
        page = self.client.get(self.url)
        report = page.context['mastery']
        groups = report['usage_groups']
        self.assertEqual({k: [r['link']['word'] for r in v['items']] for k, v in groups.items()},
                         {'miss': ['armchair'], 'help': ['cat'], 'pending': ['sun'], 'solo': ['train']})
        self.assertEqual(page.context['first_usage'], {'solo': 1, 'total': 3, 'rate': 33.3})
        self.assertEqual(page.context['suggestions'][0]['link']['id'], 'usage-compound-armchair')
        self.assertEqual([r['link']['id'] for r in report['usage']],
                         ['usage-compound-armchair', 'usage-spelling-cat', 'usage-family-sun'])
        self.assertEqual(self.client.get(self.practice).context['personal'][0], 'usage-compound-armchair')
        self.assertEqual(report['retest'][0]['link']['id'], 'usage-compound-armchair')
        for key, group in groups.items():
            self.assertContains(page, f'<details data-usage="{key}">')
            self.assertContains(page, group['label'] + ' · 1 个')
        self.assertContains(page, 'question=usage-compound-armchair#tree-workspace')
        self.attempt('usage-compound-armchair', 'solo')
        page = self.client.get(self.url)
        self.assertEqual(page.context['first_usage'], {'solo': 1, 'total': 3, 'rate': 33.3})
        self.assertEqual(page.context['suggestions'][0]['link']['id'], 'usage-spelling-cat')
        self.assertContains(page, '能独立运用 · 2 个')
        self.assertContains(page, '运用需再练 · 0 个')

    def test_same_spelling_hides_blind_retest_without_merging_senses(self):
        self.attempt('usage-spelling-lock', 'miss', 1)
        self.assertEqual(self.report()['retest'][0]['link']['id'], 'usage-spelling-lock')
        self.attempt('usage-family-lock', 'solo')
        report = self.report()
        self.assertFalse(report['retest'])
        self.assertEqual(report['words']['lock', '']['badges'], ['会拼写', '会运用'])
        self.assertEqual(report['words']['lock', '锁（名词）']['badges'], [])
        self.assertEqual(report['plan'][0]['link']['id'], 'usage-spelling-lock')

    def test_transfer_submission_and_plan_are_separate_from_today(self):
        for qid in ('transfer-hat', 'usage-spelling-hat', 'transfer-kindness'):
            for answer, hinted, expected in [('incorrect', False, 'miss'), (by_id()[qid]['answer'], True, 'help'),
                                             ('  ' + by_id()[qid]['answer'].upper(), False, 'solo')]:
                data = {'owner': f'user-{self.child.pk}', 'event_id': uuid4().hex, 'question_id': qid,
                        'answer': answer, 'hinted': hinted, 'daily_size': 0}
                response = self.client.post(reverse('words-tree-attempt'), data, content_type='application/json')
                self.assertEqual(response.json()['outcome'], expected)
                planned = [item['link']['id'] for item in self.report()['plan']]
                if qid == 'transfer-hat' and expected == 'solo':
                    self.assertEqual(planned, ['usage-spelling-hat'])
                else:
                    self.assertEqual(planned, [] if expected == 'solo' else [qid])
        self.assertFalse(TreeReviewAttempt.objects.exclude(daily_size=0).exists())

    def test_every_sense_is_verifiable_and_deduplicated(self):
        self.attempt('form-carefully', 'miss')
        self.attempt('fill-careless', 'solo')
        self.attempt('build-bilingual', 'solo')
        roots = [('family', 'care', 614), ('morphology', 'morph-prefix-bi', 503),
                 ('spelling', 'spelling-ain', 400)]
        for root, unit, total in roots:
            page = self.client.get(self.url, {'map': root, 'unit': unit})
            data = page.context['word_map']
            self.assertEqual(data['overall'], {'total': 1422, 'available': 1422, 'verified': 1})
            self.assertEqual((data['totals']['total'], data['totals']['available']), (total, total))
            for group in data['topics'].values():
                for row in group:
                    self.assertLessEqual(row['verified'], row['available'])
                    self.assertEqual(row['available'], row['total'])
            if root == 'family':
                cards = {w['word']: w for w in data['details']}
                self.assertEqual((data['selected']['available'], data['selected']['verified']), (7, 1))
                self.assertEqual(cards['care']['exercise']['id'], 'usage-family-care')
                self.assertEqual(cards['carefulness']['state'], 'ready')
                self.assertEqual(cards['carefulness']['exercise']['id'], 'recall-carefulness')
                self.assertEqual(cards['carelessly']['exercise']['id'], 'recall-carelessly')
                self.assertEqual(cards['carefully']['state'], 'tried')
                self.assertEqual(cards['careless']['state'], 'verified')
                self.assertEqual(cards['carelessness']['state'], 'ready')
                self.assertEqual(cards['carelessness']['exercise']['id'], 'recall-carelessness')
            if root == 'morphology':
                card = next(w for w in data['details'] if w['word'] == 'bilingual')
                self.assertEqual((card['state'], card['badges']), ('tried', []))
                self.assertEqual(card['exercise']['id'], 'recall-bilingual')
                self.assertEqual(data['selected']['verified'], 0)
        self.attempt('recall-bilingual', 'solo')
        self.assertEqual(self.report()['words']['bilingual', '']['badges'], ['会拼写'])
        self.assertEqual(self.client.get(self.url).context['word_map']['overall']['verified'], 2)

    def test_assisted_formats_then_unprompted_writing_and_blind_retest(self):
        for qid in ('build-bilingual', 'correct-unhappy', 'picture-armchair'):
            self.attempt(qid, 'solo', 1)
        report = self.report()
        self.assertFalse(report['pending'] or report['new'])
        self.assertEqual([r['link']['id'] for r in report['plan']],
                         ['recall-armchair', 'recall-unhappy', 'recall-bilingual'])
        self.assertEqual(report['plan'], report['retest'])
        route = '/words/tree/?root=practice&plan=retest'
        page = self.client.get(route + '&kind=fill&question=recall-bilingual')
        self.assertEqual(page.context['sample_question']['id'], 'recall-armchair')
        self.assertEqual(page.context['plan_title'], '隔天自测')
        self.assertContains(page, 'plan=retest&amp;step=2#tree-workspace')
        page = self.client.get(route + '&step=2')
        self.assertEqual(page.context['personal'], ['recall-unhappy', 'recall-bilingual', 'recall-armchair'])
        self.assertEqual(page.context['sample_question']['id'], 'recall-unhappy')
        self.assertEqual(page.context['next_question']['id'], 'recall-bilingual')
        self.assertEqual(self.client.get(route + '&step=-1').context['sample_question']['id'], 'recall-armchair')
        self.assertEqual(TreeReviewAttempt.objects.count(), 3)
        self.client.force_login(self.other)
        self.assertRedirects(self.client.get(route), self.url + '#personal', fetch_redirect_response=False)
        self.client.logout()
        self.assertIn('next=', self.client.get(route).url)

    def test_same_day_sequence_then_next_day_test_without_false_retention(self):
        self.attempt('form-carefully', 'solo')
        self.assertEqual(self.report()['plan'][0]['link']['id'], 'recall-carefully')
        self.attempt('recall-carefully', 'solo')
        self.attempt('form-carefully', 'solo')
        result = self.report()
        self.assertFalse(result['plan'] or result['retest'])
        self.assertEqual([w['link']['word'] for w in result['tomorrow']], ['carefully'])
        self.assertEqual(result['words']['carefully', '']['badges'], ['会辨认', '会拼写', '会运用'])
        for delta in (1, 3):
            with patch('words.tree_growth.timezone.localdate', return_value=self.today + timedelta(days=delta)):
                self.assertEqual([item['link']['id'] for item in self.report()['retest']], ['recall-carefully'])
        self.attempt('recall-carefully', 'solo', -1)
        with patch('words.tree_growth.timezone.localdate', return_value=self.today + timedelta(days=1)):
            result = self.report()
            self.assertFalse(result['plan'] or result['tomorrow'])
            proof = result['words']['carefully', '']['proof']
            self.assertEqual([(r['link']['id'], r['last_day']) for r in proof],
                             [('form-carefully', self.today), ('recall-carefully', self.today + timedelta(days=1))])
            self.assertNotIn('记得牢', result['words']['carefully', '']['badges'])

    def test_writing_before_choice_and_repeated_attempts_on_same_day(self):
        self.attempt('recall-carefully', 'solo', 1)
        self.attempt('form-carefully', 'solo', 1)
        self.attempt('recall-bilingual', 'help', 1)
        self.attempt('recall-bilingual', 'solo', 1)
        self.assertEqual([item['link']['id'] for item in self.report()['retest']], ['usage-morphology-bilingual'])
        self.attempt('recall-bilingual', 'miss')
        report = self.report()
        self.assertEqual(report['plan'][0]['reason'], '隔天又答错')
        self.assertFalse(report['retest'])
        self.assertFalse(report['words']['bilingual', '']['badges'])

    def test_plan_avoids_answers_in_both_directions_and_backfills_from_all_candidates(self):
        for qid in list(key for key in by_id() if key.startswith('spell-'))[:20]:
            self.attempt(qid, 'miss')
        for qid in ('recall-won', 'recall-one', 'recall-baseball', 'recall-cap', 'recall-blue', 'reading-writer'):
            self.attempt(qid, 'miss')
        ids = self.client.get(self.practice).context['personal']
        self.assertEqual(len(ids), 10)
        self.assertEqual(ids[:3], ['reading-writer', 'recall-cap', 'recall-one'])
        for qid in ('recall-won', 'recall-baseball', 'recall-blue'):
            self.assertNotIn(qid, ids)
        self.assertEqual(self.client.get(self.practice + '&step=3').context['personal'], ids[2:] + ids[:2])

    def test_usage_has_its_own_evidence_and_retention_clock(self):
        for root, word in [('spelling', 'light'), ('morphology', 'microscope'), ('morphology', 'thermometer')]:
            spell, use = 'recall-' + word, f'usage-{root}-{word}'
            self.attempt(use, 'solo', 7)
            self.attempt(spell, 'solo')
            report = self.report()
            row = report['words'][word, '']
            self.assertEqual(row['badges'], ['会拼写', '会运用'])
            self.assertCountEqual([r['question_id'] for r in row['proof']], [spell, use])
            self.attempt(use, 'solo')
            self.assertIn('记得牢', self.report()['words'][word, '']['badges'])
            for outcome in ('miss', 'help'):
                self.attempt(use, outcome)
                self.attempt(spell, 'solo')
                report = self.report()
                self.assertEqual(report['words'][word, '']['badges'], ['会拼写'])
                self.assertEqual([q['link']['id'] for q in report['plan'] if q['link']['word'] == word], [use])
            self.attempt(use, 'solo')
            self.assertEqual(self.report()['words'][word, '']['badges'], ['会拼写', '会运用'])
