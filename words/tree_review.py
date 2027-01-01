"""专项练习的账号记录。答题事件只追加，稳定题号连接课程，客户端不能代替服务端判分。"""
import json
from datetime import timedelta
from functools import lru_cache
from itertools import permutations
from uuid import UUID

from django.contrib.auth import get_user_model
from django.db import OperationalError, transaction
from django.db.models import F, Q, Window
from django.db.models.functions import RowNumber
from django.http import JsonResponse
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .models import TreeReviewAttempt
from .tree_practice import answer_mode, get_questions

INTERVALS = (1, 3, 7, 14, 30)
ATTEMPT_FIELDS = {'owner', 'event_id', 'question_id', 'answer', 'hinted', 'daily_size'}
HINT_SOURCES = ('', 'click', 'speech')


@lru_cache(maxsize=1)
def by_id():
    return {q['id']: q for q in get_questions()}


def review_history(user):
    if not user.is_authenticated:
        return []
    # 各知识点只统计最近十次。额外保留今日复习的进度，即使同一题随后被反复练习。
    records = (TreeReviewAttempt.objects.filter(user=user)
               .annotate(rank=Window(RowNumber(), partition_by='question_id', order_by=F('pk').desc()))
               .filter(Q(rank__lte=10) | Q(day=timezone.localdate(), daily_size__gt=0))
               .order_by('-pk').values('question_id', 'outcome', 'day', 'daily_size', 'step', 'due'))
    return list(records)


def typed_word(value):
    if not isinstance(value, str) or len(value) > 100:
        raise ValueError
    word = value.strip().lower()
    if not word.isascii() or not word.isalpha() or len(word) > 48:
        raise ValueError
    return word


def mark_answer(question, answer):
    """返回可用于重试比对的规范答案和判定。纠错的三项作为一次作答。"""
    kind = question['kind']
    if kind == 'correct':
        if not isinstance(answer, dict) or set(answer) != {'mark', 'word', 'reason'}:
            raise ValueError
        mark, reason = answer['mark'], answer['reason']
        if (type(mark) is not int or not 0 <= mark < len(question['typo'])
                or type(reason) is not int or not 0 <= reason < len(question['reasons'])):
            raise ValueError
        word = typed_word(answer['word'])
        return [mark, word, reason], mark in question['marks'] and word == question['answer'] and reason == 0
    if answer_mode(question) in ('spell', 'fill', 'reading'):
        answer = typed_word(answer)
    elif not isinstance(answer, str) or not answer.strip() or len(answer) > 100:
        raise ValueError
    elif kind in ('build', 'picture'):
        if not any(''.join(parts) == answer for parts in permutations(question['choices'])):
            raise ValueError
    elif answer not in question['choices']:
        raise ValueError
    return answer, answer == question['answer']


def parse_attempt(data):
    # hint_source 可省略：旧页面只报是否看过提示。
    if not isinstance(data, dict) or not ATTEMPT_FIELDS <= set(data) <= ATTEMPT_FIELDS | {'hint_source'}:
        raise ValueError
    if not isinstance(data['event_id'], str):
        raise ValueError
    event_id = UUID(data['event_id'])
    question_id, size = data['question_id'], data['daily_size']
    if not isinstance(question_id, str) or question_id not in by_id():
        raise ValueError
    if type(size) is not int or size not in (0, 5, 6, 7, 8, 9, 10) or type(data['hinted']) is not bool:
        raise ValueError
    source = data.get('hint_source', '')
    if source not in HINT_SOURCES or bool(source) > data['hinted']:
        raise ValueError
    answer, correct = mark_answer(by_id()[question_id], data['answer'])
    outcome = 'miss' if not correct else 'help' if data['hinted'] else 'solo'
    # 同一事件 ID 重试可以安全确认。不同答案即使同为错误也应报告冲突。
    content = json.dumps([question_id, answer, data['hinted'], size])
    signature = salted_hmac('words.review.' + str(event_id), content, algorithm='sha256').hexdigest()
    return event_id, {'question_id': question_id, 'outcome': outcome, 'fingerprint': signature,
                      # 看过提示却没有来源的，按学习者点开提示记录。
                      'hint_source': source or 'click' if data['hinted'] else '',
                      'daily_size': size, 'day': timezone.localdate()}


def next_review(previous, day, outcome):
    if outcome != 'solo':
        return 0, day + timedelta(days=1)
    if previous and day < previous.due:
        return previous.step, previous.due
    step = min((previous.step if previous else 0) + 1, len(INTERVALS))
    return step, day + timedelta(days=INTERVALS[step - 1])


@transaction.atomic
def record_attempt(user, event_id, fields):
    # 包括该题的首次作答在内，同一账号的排程依次更新。客户端不指定日期和阶段。
    get_user_model().objects.select_for_update().only('pk').get(pk=user.pk)
    events = TreeReviewAttempt.objects.filter(user=user)
    existing = events.filter(event_id=event_id).first()
    if existing:
        return existing
    previous = events.filter(question_id=fields['question_id']).order_by('-pk').first()
    step, due = next_review(previous, fields['day'], fields['outcome'])
    return TreeReviewAttempt.objects.create(user=user, event_id=event_id, step=step, due=due, **fields)


@never_cache
@require_POST
def submit_attempt(request):
    if not request.user.is_authenticated:
        return JsonResponse({'error': '请重新登录后刷新页面。'}, status=401)
    if len(request.body) > 2048:
        return JsonResponse({'error': '请求过大。'}, status=413)
    try:
        data = json.loads(request.body)
        event_id, fields = parse_attempt(data)
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({'error': '请刷新页面后重新答题。'}, status=400)
    if data['owner'] != f'user-{request.user.pk}':
        return JsonResponse({'error': '账号已切换，请刷新页面。'}, status=409)
    try:
        attempt = record_attempt(request.user, event_id, fields)
    except OperationalError:
        return JsonResponse({'error': '暂时无法保存，请重试。'}, status=503)
    if attempt.fingerprint != fields['fingerprint']:
        return JsonResponse({'error': '该次提交已有不同答案，请刷新页面。'}, status=409)
    return JsonResponse({'question_id': attempt.question_id, 'outcome': attempt.outcome,
                         'day': attempt.day, 'daily_size': attempt.daily_size,
                         'step': attempt.step, 'due': attempt.due})
