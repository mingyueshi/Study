"""场景单词 API：全量 state 下发（与 legacy 同构），掌握标记双轨。"""
import json

from django.db import OperationalError
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from . import services
from .counterparts import add_counterparts
from .directory import add_topic_links, scene_directory, textbook_entries
from .scene_materials import add_scene_materials
from .time_blocks import attach as add_time_blocks, owned_scenes, sidebar_blocks

MAX_BODY = 2000


@ensure_csrf_cookie
@never_cache
@require_GET
def page(request):
    state = services.state_payload(services.owner_filter(request))
    add_scene_materials(state)
    add_counterparts(state)
    books = textbook_entries()
    add_time_blocks(state, books)
    add_topic_links(state)
    state['textbook_words'] = list(books.values())
    groups = [{'id': group['id'], 'zh': group['zh'], 'emoji': group['emoji'], 'total': len(group['pairs'])}
              for group in state['counterparts']]
    return render(request, 'words/play.html', {
        'state': state, 'counterpart_groups': groups,
        'topics': scene_directory(state, blocks=sidebar_blocks(), hidden=owned_scenes()),
    })


@never_cache
@require_GET
def state(request):
    return JsonResponse(services.state_payload(services.owner_filter(request)))


@never_cache
@require_POST
def learn(request):
    if len(request.body) > MAX_BODY:
        return JsonResponse({'error': '请求过大。'}, status=413)
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({'error': '请求格式不正确。'}, status=400)
    if not isinstance(data, dict) or data.get('schema_version') != 3:
        return JsonResponse({'error': '词卡接口已升级，请刷新页面。', 'schema_version': 3}, status=409)
    import uuid
    try:
        target_id = uuid.UUID(data.get('target_id', ''))
    except (ValueError, TypeError, AttributeError):
        return JsonResponse({'error': '需要有效 target_id。'}, status=400)
    if not isinstance(data.get('learned'), bool) or type(data.get('revision')) is not int or not 0 <= data['revision'] < 2147483647:
        return JsonResponse({'error': '需要 learned 与非负 revision。'}, status=400)
    if type(data.get('presentation_revision')) is not int or data['presentation_revision'] < 0 or 'chinese_version_id' not in data:
        return JsonResponse({'error': '中文呈现信息缺失，请刷新页面。'}, status=409)
    try:
        if data['chinese_version_id'] is not None:
            uuid.UUID(data['chinese_version_id'])
    except (ValueError, TypeError, AttributeError):
        return JsonResponse({'error': '呈现版本无效。'}, status=400)
    from words.models import LearningTarget, WordProgress
    owner = services.owner_filter(request)
    # 掌握跃迁（False → True）才记激励；游客没有积分，services 里静默跳过。
    pre_learned = bool(WordProgress.objects.filter(target_id=target_id, **owner).values_list('learned', flat=True).first()) \
        if request.user.is_authenticated else False
    try:
        row = services.set_learned(owner, target_id, data['learned'], data['revision'], chinese_version_id=data['chinese_version_id'], presentation_revision=data['presentation_revision'])
    except LearningTarget.DoesNotExist:
        return JsonResponse({'error': '学习目标不存在。'}, status=404)
    except services.ProgressConflict as error:
        return JsonResponse({'error': str(error)}, status=409)
    except OperationalError:
        return JsonResponse({'error': '数据库暂忙，请重试。'}, status=503)
    payload = {'schema_version': 3, 'target_id': str(row.target_id), 'learned': row.learned, 'revision': row.revision}
    if request.user.is_authenticated and data['learned'] and not pre_learned:
        from incentives.services import record_event
        rewards = record_event(request.user, 'words_learned', request=request)
        if rewards:
            payload['rewards'] = rewards
    return JsonResponse(payload)
