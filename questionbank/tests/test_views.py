"""视图：页面 GET 零写入、判分端点、游客会话双轨与错题本。"""
import json

from django.conf import settings
from django.test import TestCase
from django.urls import reverse

from questionbank.importing import import_batch
from questionbank.models import AnswerRecord, Question

from .test_models import make_question

CHOICE = {'options': ['háo', 'hào'], 'answer': 0, 'explanation': '「号」读 háo。'}


def seed_choice():
    question = make_question(payload=CHOICE)
    question.save()
    return question


OLYMPIAD = {'options': ['6 只', '3 只'], 'answer': 0, 'explanation': '假设全是鸡，差出的脚除以 2。'}


def seed_olympiad(**overrides):
    fields = dict(track='olympiad', tags=['鸡兔同笼'], payload=OLYMPIAD,
                  source_key='primary-olympiad', source_ref='olympiad:jitu:01')
    fields.update(overrides)
    question = make_question(**fields)
    question.save()
    return question


def post_answer(client, payload, owner='guest'):
    return client.post(reverse('questionbank-answer'), data=json.dumps(payload),
                       content_type='application/json', headers={'X-Questionbank-Owner': owner})


class HomeViewTests(TestCase):
    def test_home_renders_and_keeps_guest_session_free(self):
        seed_choice()
        response = self.client.get(reverse('questionbank'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '挑战题库')
        # 页面 GET 不得创建会话：响应里不应有 Set-Cookie 会话。
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)

    def test_home_counts_zero_for_fresh_owner(self):
        seed_choice()
        page = self.client.get(reverse('questionbank'))
        self.assertEqual(page.context['summary']['answered'], 0)

    def test_home_lists_olympiad_as_peer_area(self):
        """题库首页四张同级领域卡：数学/语文/英语/奥数；总数按全轨计。"""
        seed_choice()
        seed_olympiad()
        page = self.client.get(reverse('questionbank'))
        cards = {card['title']: card for card in page.context['cards']}
        self.assertEqual(set(cards), {'数学', '语文', '英语', '奥数'})
        self.assertEqual(cards['数学']['count'], 1)
        self.assertEqual(cards['语文']['count'], 0)
        self.assertEqual(cards['奥数']['count'], 1)
        self.assertEqual(cards['奥数']['practice_url'], reverse('questionbank-olympiad-practice'))
        self.assertEqual(cards['奥数']['wrong_query'], '?track=olympiad')
        self.assertEqual(page.context['total'], 2, '题库首页总数按普通＋奥数全轨计。')

    def test_home_stats_split_tracks_and_count_only_playable_wrong_questions(self):
        from accounts.models import User

        user = User.objects.create_user(username='track-student')
        self.client.force_login(user)
        regular = seed_choice()
        olympiad = seed_olympiad()
        disabled = make_question(area='english', source_ref='disabled:example', active=False)
        disabled.save()
        AnswerRecord.objects.create(question=regular, user=user, correct=True)
        AnswerRecord.objects.create(question=olympiad, user=user, correct=False)
        AnswerRecord.objects.create(question=disabled, user=user, correct=False)

        page = self.client.get(reverse('questionbank'))
        cards = {card['title']: card for card in page.context['cards']}
        self.assertEqual(cards['数学']['answered'], 1)
        self.assertEqual(cards['英语']['answered'], 1)
        self.assertEqual(cards['奥数']['answered'], 1)
        self.assertEqual(page.context['summary']['answered'], 3)
        wrong = self.client.get(reverse('questionbank-wrong'))
        self.assertEqual(page.context['wrong_count'], 1)
        self.assertEqual(page.context['wrong_count'], wrong.context['count'])
        practice = self.client.get(reverse('questionbank-olympiad-practice'), {'mode': 'wrong'})
        self.assertEqual([row['uuid'] for row in practice.context['questions']], [str(olympiad.uuid)])


class PracticeViewTests(TestCase):
    def test_page_embeds_questions_without_answers(self):
        question = seed_choice()
        response = self.client.get(reverse('questionbank-practice'))
        self.assertEqual(response.status_code, 200)
        items = response.context['questions']
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]['uuid'], str(question.uuid))
        self.assertNotIn(CHOICE['explanation'], response.content.decode())

    def test_area_filter_and_size(self):
        seed_choice()
        chinese = make_question(area='chinese', source_ref='chinese:u1-1:poly:号')
        chinese.save()
        response = self.client.get(reverse('questionbank-practice'), {'area': 'math'})
        self.assertEqual(len(response.context['questions']), 1)
        self.assertEqual(response.context['questions'][0]['area'], 'math')
        self.assertEqual(response.context['area'], 'math')
        sidebar = response.content.decode().split('<aside class="qb-side ', 1)[1].split('</aside>', 1)[0]
        self.assertIn('aria-label="学科筛选"', sidebar)
        self.assertIn('aria-label="每组题量"', sidebar)
        self.assertIn('aria-label="专题导航"', sidebar)
        self.assertNotIn('data-qb-feedback', sidebar)
        self.assertContains(response, 'data-qb-feedback')

    def test_unknown_area_falls_back_to_all(self):
        seed_choice()
        response = self.client.get(reverse('questionbank-practice'), {'area': 'history'})
        self.assertEqual(response.context['area'], '')
        self.assertEqual(len(response.context['questions']), 1)

    def test_wrong_mode_without_history_shows_empty(self):
        seed_choice()
        response = self.client.get(reverse('questionbank-practice'), {'mode': 'wrong'})
        self.assertTrue(response.context['empty_wrong'])
        self.assertEqual(response.context['questions'], [])
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)


class GrammarPracticeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        path = settings.BASE_DIR / 'questionbank/data/questions/2026-11-grammar-quiz.json'
        import_batch(json.loads(path.read_text(encoding='utf-8')))
        cls.disabled = Question.objects.get(source_key='primary-grammar', source_ref='grammar:gr2-1:quiz')
        cls.disabled.active = False
        cls.disabled.save(update_fields=['active'])
        cls.unrelated = make_question(area='english', source_ref='grammar:gr2-2:quiz')
        cls.unrelated.save()
        seed_olympiad()

    def test_chapter_practice_and_wrong_retry_share_one_scope(self):
        chapter_url = reverse('grammar', query={'chapter': 'nouns'})
        practice_url = reverse('questionbank-grammar-practice', args=['nouns'])
        wrong_url = reverse('questionbank-grammar-wrong', args=['nouns'])
        lesson = self.client.get(chapter_url)
        self.assertContains(lesson, f'href="{practice_url}">练本章')

        practice = self.client.get(practice_url, {'area': 'math', 'count': 5})
        self.assertContains(practice, f'data-practice-url="{practice_url}"')
        self.assertContains(practice, f'href="{wrong_url}"')
        self.assertEqual(practice.context['home_url'], chapter_url)
        self.assertNotIn(settings.SESSION_COOKIE_NAME, practice.cookies)
        items = practice.context['questions']
        expected = Question.objects.filter(source_key='primary-grammar', active=True, source_ref__in=[
            'grammar:gr2-2:quiz', 'grammar:gr2-3:quiz', 'grammar:gr2-4:quiz',
        ])
        self.assertEqual(len(items), 3)
        self.assertEqual({row['uuid'] for row in items}, {str(question.uuid) for question in expected})

        row = items[0]
        question = expected.get(uuid=row['uuid'])
        correct = question.payload['answer']
        miss = (correct + 1) % len(question.payload['options'])
        self.assertIs(post_answer(self.client, {
            'uuid': row['uuid'], 'attempt_id': row['attempt_id'], 'given': {'value': miss},
        }).json()['correct'], False)
        post_answer(self.client, {'uuid': str(self.unrelated.uuid), 'given': {
            'value': (self.unrelated.payload['answer'] + 1) % len(self.unrelated.payload['options']),
        }})

        wrong = self.client.get(wrong_url, {'track': 'olympiad', 'count': 5})
        self.assertEqual([record['stem'] for record in wrong.context['rows']], [question.stem])
        self.assertEqual(wrong.context['filters'], [])
        self.assertContains(wrong, f'formaction="{practice_url}#qb-practice"')
        retry_query = {'mode': 'wrong', 'new': '1', 'count': 5, 'from_wrong': 'regular'}
        retry = self.client.get(practice_url, retry_query)
        self.assertTrue(retry.context['mode_wrong'])
        self.assertContains(retry, f'data-practice-url="{practice_url}"')
        self.assertEqual(retry.context['wrong_url'], f'{wrong_url}?count=5#qb-wrong')
        retry_items = retry.context['questions']
        self.assertEqual([item['uuid'] for item in retry_items], [row['uuid']])
        self.assertIs(post_answer(self.client, {
            'uuid': row['uuid'], 'attempt_id': retry_items[0]['attempt_id'], 'given': {'value': correct},
        }).json()['correct'], True)
        self.assertContains(self.client.get(wrong_url), '本章没有待重练的错题')
        self.assertContains(self.client.get(practice_url, retry_query), '本章没有待重练的错题')
        self.assertEqual(self.client.get(reverse('questionbank-wrong')).context['count'], 1)

    def test_unknown_chapter_does_not_open_a_broader_pool(self):
        for name in ('questionbank-grammar-practice', 'questionbank-grammar-wrong'):
            self.assertEqual(self.client.get(reverse(name, args=['no-such-chapter'])).status_code, 404)


class AnswerApiTests(TestCase):
    def test_correct_choice_answer_creates_record(self):
        question = seed_choice()
        response = post_answer(self.client, {'uuid': str(question.uuid), 'given': {'value': 0}})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['correct'])
        self.assertEqual(response.json()['reveal'], 'háo')
        self.assertEqual(AnswerRecord.objects.count(), 1)

    def test_wrong_answer_records_and_reveals(self):
        question = seed_choice()
        response = post_answer(self.client, {'uuid': str(question.uuid), 'given': {'value': 1}})
        self.assertFalse(response.json()['correct'])
        self.assertEqual(AnswerRecord.objects.get().correct, False)

    def test_guest_session_created_on_first_post(self):
        question = seed_choice()
        response = post_answer(self.client, {'uuid': str(question.uuid), 'given': {'value': 0}})
        self.assertIn(settings.SESSION_COOKIE_NAME, response.cookies, 'POST 写入路径才允许建会话。')
        self.assertTrue(AnswerRecord.objects.get().guest_key)

    def test_logged_in_answer_belongs_to_user(self):
        from accounts.models import User

        user = User.objects.create_user(username='kid', password='x' * 12)
        self.client.force_login(user)
        question = seed_choice()
        post_answer(self.client, {'uuid': str(question.uuid), 'given': {'value': 0}}, owner=f'user-{user.pk}')
        record = AnswerRecord.objects.get()
        self.assertEqual(record.user, user)
        self.assertEqual(record.guest_key, '')

    def test_old_page_cannot_credit_another_student_or_guest(self):
        from accounts.models import User
        from incentives.models import PointEvent

        first = User.objects.create_user(username='first-student')
        second = User.objects.create_user(username='second-student')
        self.client.force_login(first)
        seed_choice()
        page = self.client.get(reverse('questionbank-practice'))
        owner = f'user-{first.pk}'
        self.assertContains(page, f'data-owner="{owner}"')
        question = page.context['questions'][0]
        data = {'uuid': question['uuid'], 'attempt_id': question['attempt_id'],
                'revision': question['revision'], 'given': {'value': 0}}
        self.client.logout()
        self.assertEqual(post_answer(self.client, data, owner).status_code, 409)
        self.client.force_login(second)
        for old_owner in (owner, 'guest'):
            response = post_answer(self.client, data, old_owner)
            self.assertEqual(response.status_code, 409)
            self.assertEqual(response.json()['code'], 'owner_changed')
        self.assertEqual(AnswerRecord.objects.count(), 0)
        self.assertEqual(PointEvent.objects.count(), 0)

    def test_selfcheck_rewards_have_distinct_labels_and_share_the_daily_cap(self):
        from accounts.models import User
        from incentives.models import PointEvent
        from incentives.rules import EVENT_RULES
        from incentives.services import stats_for

        user = User.objects.create_user(username='selfcheck-student')
        self.client.force_login(user)
        owner = f'user-{user.pk}'
        code = 'questionbank_correct'
        cap = EVENT_RULES[code]['daily_cap']
        PointEvent.objects.bulk_create([PointEvent(user=user, code=code, points=2, note='挑战题库答对')
                                        for _ in range(cap - 1)])
        question = make_question(type='selfcheck', payload={'answer': '十万'})
        question.save()
        response = post_answer(self.client, {'uuid': str(question.uuid), 'given': {'self': 'right'}}, owner)
        award = next(row for row in response.json()['rewards'] if row['type'] == 'points')
        self.assertEqual(award['label'], '挑战题库自评做对')
        self.assertEqual(award['points'], 2)
        self.assertEqual(PointEvent.objects.filter(note=award['label']).count(), 1)
        self.assertEqual(stats_for(user)[code], 1)
        summary = self.client.get(reverse('questionbank')).context['summary']
        self.assertEqual((summary['correct'], summary['selfchecked']), (0, 1))
        objective = seed_olympiad()
        post_answer(self.client, {'uuid': str(objective.uuid), 'given': {'value': 0}}, owner)
        self.assertEqual(PointEvent.objects.filter(code=code).count(), cap)
        self.assertEqual(stats_for(user)[code], 2)

    def test_rejects_bad_requests(self):
        question = seed_choice()
        self.assertEqual(self.client.post(reverse('questionbank-answer'), data='[]',
                                          content_type='application/json').status_code, 400)
        self.assertEqual(self.client.post(reverse('questionbank-answer'), data='not json',
                                          content_type='application/json').status_code, 400)
        self.assertEqual(post_answer(self.client, {'uuid': str(question.uuid)}).status_code, 400)
        self.assertEqual(post_answer(self.client, {'uuid': 'abc', 'given': {'value': 0}}).status_code, 400)
        self.assertEqual(post_answer(self.client, {'uuid': str(question.uuid), 'given': {'value': 9}}).status_code, 400)
        unknown = make_question(source_ref='math:not-imported').uuid
        self.assertEqual(post_answer(self.client, {'uuid': str(unknown), 'given': {'value': 0}}).status_code, 400)
        self.assertEqual(AnswerRecord.objects.count(), 0)

    def test_retry_keeps_one_answer_and_one_award_but_new_practice_can_score(self):
        from accounts.models import User
        from incentives.models import PointEvent

        user = User.objects.create_user(username='retry-student')
        self.client.force_login(user)
        owner = f'user-{user.pk}'
        seed_choice()
        url = reverse('questionbank-practice')
        question = self.client.get(url).context['questions'][0]
        submission = {'uuid': question['uuid'], 'attempt_id': question['attempt_id'],
                      'revision': question['revision'], 'given': {'value': 0}}
        self.assertTrue(post_answer(self.client, submission, owner).json()['correct'])
        self.assertTrue(post_answer(self.client, submission, owner).json()['correct'])
        self.assertEqual(post_answer(self.client, {**submission, 'given': {'value': 1}}, owner).status_code, 409)
        self.assertEqual(AnswerRecord.objects.count(), 1)
        self.assertEqual(PointEvent.objects.filter(code='questionbank_correct').count(), 1)
        submission['attempt_id'] = self.client.get(url).context['questions'][0]['attempt_id']
        self.assertEqual(PointEvent.objects.get().note, '挑战题库答对')
        self.assertTrue(post_answer(self.client, submission, owner).json()['correct'])
        self.assertEqual(AnswerRecord.objects.count(), 2)

    def test_saved_question_revision_prevents_answering_changed_content(self):
        question = seed_choice()
        client_question = self.client.get(reverse('questionbank-practice')).context['questions'][0]
        question.stem += '（已修订）'
        question.save(update_fields=['stem'])
        response = post_answer(self.client, {
            'uuid': client_question['uuid'], 'attempt_id': client_question['attempt_id'],
            'revision': client_question['revision'], 'given': {'value': 0},
        })
        self.assertEqual(response.status_code, 409)
        self.assertEqual(AnswerRecord.objects.count(), 0)


class WrongViewTests(TestCase):
    def test_wrong_book_lists_latest_wrong(self):
        question = seed_choice()
        post_answer(self.client, {'uuid': str(question.uuid), 'given': {'value': 1}})
        response = self.client.get(reverse('questionbank-wrong'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual([row['stem'] for row in response.context['rows']], [question.stem])
        self.assertEqual(response.context['rows'][0]['reveal'], 'háo')

    def test_wrong_book_empty_for_fresh_guest(self):
        seed_choice()
        response = self.client.get(reverse('questionbank-wrong'))
        self.assertEqual(response.context['rows'], [])
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)


class OlympiadViewTests(TestCase):
    def test_hints_are_available_before_answer_without_revealing_full_solution(self):
        from .test_data import load_batches

        entry = next(entry for _, batch in load_batches() for entry in batch['questions']
                     if entry['source_ref'] == 'olympiad:practice:jitu:01')
        question = Question(**entry)
        question.save()
        page = self.client.get(reverse('questionbank-olympiad-practice'), {'tag': '鸡兔同笼', 'count': 5})
        item = page.context['questions'][0]
        self.assertEqual(len(item['hints']), 2)
        for secret in ('answer', 'explanation', 'steps'):
            self.assertNotIn(secret, item)
        self.assertNotContains(page, entry['payload']['explanation'])
        self.assertContains(page, '本机挑战榜')
        self.assertContains(page, 'sidebar-layout.js')
        self.assertEqual(AnswerRecord.objects.count(), 0)
        self.assertNotIn(settings.SESSION_COOKIE_NAME, page.cookies)
        verdict = post_answer(self.client, {'uuid': item['uuid'], 'attempt_id': item['attempt_id'],
                                           'given': {'value': entry['payload']['answer']}}).json()
        self.assertTrue(verdict['correct'])
        self.assertEqual(verdict['explanation'], entry['payload']['explanation'])

    def test_leaderboard_scope_separates_accounts_and_guests(self):
        from accounts.models import User

        url = reverse('questionbank-olympiad')
        self.assertEqual(self.client.get(url).context['leaderboard_scope'], 'guest')
        user = User.objects.create_user(username='rank-student')
        self.client.force_login(user)
        self.assertEqual(self.client.get(url).context['leaderboard_scope'], f'user-{user.pk}')

    def test_landing_renders_track_stats(self):
        seed_olympiad()
        response = self.client.get(reverse('questionbank-olympiad'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '奥数挑战')
        self.assertEqual(response.context['total'], 1)
        self.assertEqual(response.context['tags'], [{'tag': '鸡兔同笼', 'count': 1}])

    def test_olympiad_practice_serves_only_olympiad(self):
        seed_choice()
        olympiad = seed_olympiad()
        response = self.client.get(reverse('questionbank-olympiad-practice'))
        self.assertEqual([item['uuid'] for item in response.context['questions']],
                         [str(olympiad.uuid)])
        self.assertNotContains(response, 'aria-label="学科筛选"')
        self.assertContains(response, 'aria-label="题型筛选"')

    def test_pronunciation_only_loads_for_english_and_mixed_practice(self):
        for area, enabled in (('math', False), ('english', True), ('', True)):
            with self.subTest(area=area):
                page = self.client.get(reverse('questionbank-practice'), {'area': area})
                self.assertEqual('speech.js' in page.content.decode(), enabled)
        self.assertNotContains(self.client.get(reverse('questionbank-olympiad-practice')), 'speech.js')

    def test_regular_practice_excludes_olympiad(self):
        regular = seed_choice()
        seed_olympiad()
        response = self.client.get(reverse('questionbank-practice'))
        self.assertEqual([item['uuid'] for item in response.context['questions']],
                         [str(regular.uuid)])
        self.assertNotContains(response, 'aria-label="题型筛选"')

    def test_tag_filter_and_unknown_tag_ignored(self):
        seed_olympiad()
        seed_olympiad(tags=['行程问题'], source_ref='olympiad:xingcheng:01')
        response = self.client.get(reverse('questionbank-olympiad-practice'), {'tag': '鸡兔同笼'})
        self.assertEqual(response.context['tag'], '鸡兔同笼')
        self.assertEqual(len(response.context['questions']), 1)
        stray = self.client.get(reverse('questionbank-practice'), {'tag': '鸡兔同笼'})
        self.assertEqual(stray.context['tag'], '', '普通轨不接受主题过滤。')
        unknown = self.client.get(reverse('questionbank-olympiad-practice'), {'tag': '数论'})
        self.assertEqual(unknown.context['tag'], '')
        self.assertEqual(len(unknown.context['questions']), 2)


class WrongTrackTests(TestCase):
    def test_wrong_rows_carry_track_and_filter(self):
        regular = seed_choice()
        olympiad = seed_olympiad()
        post_answer(self.client, {'uuid': str(regular.uuid), 'given': {'value': 1}})
        post_answer(self.client, {'uuid': str(olympiad.uuid), 'given': {'value': 1}})
        page = self.client.get(reverse('questionbank-wrong'))
        self.assertEqual([item['count'] for item in page.context['filters']], [2, 1, 1])
        badges = [row['track'] for row in page.context['rows']]
        self.assertEqual(badges.count('奥数'), 1)
        filtered = self.client.get(reverse('questionbank-wrong'), {'track': 'olympiad', 'count': 20})
        self.assertEqual(len(filtered.context['rows']), 1)
        self.assertEqual([item['count'] for item in filtered.context['filters']], [2, 1, 1])
        self.assertEqual(filtered.context['size'], 20)
        self.assertContains(filtered, f'formaction="{reverse("questionbank-olympiad-practice")}#qb-practice"')
        regular_view = self.client.get(reverse('questionbank-wrong'), {'track': 'regular'})
        self.assertEqual(len(regular_view.context['rows']), 1)
        self.assertContains(regular_view, f'formaction="{reverse("questionbank-practice")}#qb-practice"')

    def test_wrong_retry_returns_to_the_book_filter_with_the_selected_round_size(self):
        olympiad_url = reverse('questionbank-olympiad-practice')
        book = reverse('questionbank-wrong')
        for source, query in [('all', '?count=5'), ('olympiad', '?count=5&track=olympiad')]:
            with self.subTest(source=source):
                response = self.client.get(olympiad_url, {'mode': 'wrong', 'count': 5, 'from_wrong': source})
                self.assertEqual(response.context['wrong_url'], f'{book}{query}#qb-wrong')
                self.assertIn(f'from_wrong={source}', response.context['restart_url'])
        invalid = self.client.get(olympiad_url, {'mode': 'wrong', 'from_wrong': 'https://invalid.example/'})
        self.assertEqual(invalid.context['wrong_url'], f'{book}?track=olympiad')
