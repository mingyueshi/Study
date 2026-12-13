"""专题单题提交。题池与判分规则由各专题维护，作答与奖励只在首写时落库。"""
import json
from uuid import UUID, uuid4

from django.db import transaction
from django.http import JsonResponse


def _topic_owner(request):
    return f'user-{request.user.pk}' if request.user.is_authenticated else 'guest'


def new_attempt(request):
    return {'attempt_id': uuid4(), 'topic_owner': _topic_owner(request)}


def parse_attempt(request, *fields, max_bytes=2000):
    if request.content_type != 'application/json' or len(request.body) > max_bytes:
        return None
    try:
        data = json.loads(request.body)
        if not isinstance(data, dict) or not all(
            isinstance(data.get(key), str) for key in ('attempt_id', 'chosen', *fields)
        ):
            return None
        data['attempt_id'] = UUID(data['attempt_id'])
    except (ValueError, RecursionError):
        return None
    return data


@transaction.atomic
def record_attempt(request, model, owner_filter, attempt_id, reward_code, **fields):
    from incentives.services import record_event, take_awards

    # 先检查出题时的登录状态，再用当前会话确定实际归属。旧页不能给新账号或游客首写。
    if request.headers.get('X-Topic-Owner') != _topic_owner(request):
        return JsonResponse({'code': 'owner_changed', 'error': '登录状态已变化，请刷新后重新练习。'}, status=409)
    owner = owner_filter(request)

    # 唯一约束仲裁并发首写。身份和内容都相同才是重试，换题或换账号不能复用旧标识。
    record, created = model.objects.get_or_create(
        attempt_id=attempt_id, defaults={**owner, **fields},
    )
    if not created:
        if (record.user_id != getattr(owner.get('user'), 'pk', None)
                or record.guest_key != owner.get('guest_key', '')
                or any(getattr(record, key) != value for key, value in fields.items())):
            return JsonResponse({'error': '这次作答已提交，请刷新后再练。'}, status=409)
        return JsonResponse({'ok': True})

    if request.user.is_authenticated and record.correct:
        record_event(request.user, reward_code, request=request)
    rewards = take_awards(request)
    return JsonResponse({'ok': True} | ({'rewards': rewards} if rewards else {}))
