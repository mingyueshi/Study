"""作文草稿的双轨归属与保存（仿 words.services 的场景单词模式）。"""

import json
from uuid import UUID

from django.db import transaction
from django.utils.crypto import salted_hmac

from .models import DraftCreation, WritingDraft

GUEST_KEY = 'writing_guest'
MAX_TITLE = 120
MAX_CONTENT = 20000
MAX_BODY = 32000


class DraftConflict(Exception):
    """revision 不匹配：别人或另一标签页已保存更新版本。"""


def owner_filter(request):
    """登录挂账号，游客挂会话键；与接龙、场景单词同约定，不合并账号。"""
    if request.user.is_authenticated:
        return {'user': request.user}
    if not request.session.session_key:
        request.session.create()
    key = request.session.get(GUEST_KEY)
    if not key:
        key = request.session.session_key
        request.session[GUEST_KEY] = key
    return {'guest_key': key}


def autosave_scope(request):
    """浏览器暂存的隔离标识。读取页面时不创建游客会话。"""
    if request.user.is_authenticated:
        identity = f'user:{request.user.pk}:{request.user.date_joined.isoformat()}'
    else:
        guest_key = request.session.get(GUEST_KEY)
        if not guest_key:
            return ''
        identity = f'guest:{guest_key}'
    return salted_hmac('writing.autosave', identity, algorithm='sha256').hexdigest()


def parse_draft_payload(request, require_revision):
    """校验 JSON 请求体；返回 (data, error_response)。"""
    from django.http import JsonResponse

    if request.content_type != 'application/json':
        return None, JsonResponse({'error': '请使用 application/json。'}, status=415)
    if len(request.body) > MAX_BODY:
        return None, JsonResponse({'error': '请求过大。'}, status=413)
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return None, JsonResponse({'error': 'JSON 格式不正确。'}, status=400)
    if not isinstance(data, dict):
        return None, JsonResponse({'error': 'JSON 格式不正确。'}, status=400)
    if require_revision:
        if type(data.get('revision')) is not int or data['revision'] < 0:
            return None, JsonResponse({'error': '需要 revision 非负整数。'}, status=400)
        if request.method == 'DELETE':
            return data, None
    else:
        try:
            data['request_id'] = UUID(data.get('request_id'))
        except (ValueError, TypeError, AttributeError):
            return None, JsonResponse({'error': '新建标识无效，请刷新后再保存。'}, status=400)
    if type(data.get('title')) is not str or type(data.get('content')) is not str:
        return None, JsonResponse({'error': '需要 title 与 content 字符串。'}, status=400)
    if len(data['title']) > MAX_TITLE:
        return None, JsonResponse({'error': f'标题不超过 {MAX_TITLE} 字。'}, status=400)
    if len(data['content']) > MAX_CONTENT:
        return None, JsonResponse({'error': f'正文不超过 {MAX_CONTENT} 字。'}, status=400)
    if 'topic_title' in data and (type(data['topic_title']) is not str or len(data['topic_title']) > 120):
        return None, JsonResponse({'error': 'topic_title 需为不超过 120 字的字符串。'}, status=400)
    return data, None


def draft_payload(draft):
    """草稿的对外 JSON 形状（revision 用于并发保护）。"""
    return {
        'id': str(draft.pk), 'topic_title': draft.topic_title, 'title': draft.title,
        'content': draft.content, 'revision': draft.revision,
        'created_at': draft.created_at.isoformat(timespec='seconds'),
        'updated_at': draft.updated_at.isoformat(timespec='seconds'),
    }


def list_drafts(request):
    return WritingDraft.objects.filter(**owner_filter(request)).order_by('-updated_at', '-pk')[:100]


def _locked_draft(request, pk, revision):
    draft = WritingDraft.objects.select_for_update().get(pk=pk, **owner_filter(request))
    if draft.revision != revision:
        raise DraftConflict
    return draft


@transaction.atomic
def delete_draft(request, pk, revision):
    _locked_draft(request, pk, revision).delete()


@transaction.atomic
def save_draft(request, data, draft=None):
    """新建请求和草稿一起提交，重试只返回原稿。修改和删除共用同一套版本检查。"""
    fields = {'title': data['title'].strip(), 'content': data['content'],
              'topic_title': data.get('topic_title', draft.topic_title if draft else '')}
    if draft is not None:
        draft = _locked_draft(request, draft.pk, data['revision'])
        for key, value in fields.items():
            setattr(draft, key, value)
        draft.revision += 1
        draft.full_clean(exclude=('user', 'guest_key'))
        draft.save()
        return draft

    receipt, created = DraftCreation.objects.get_or_create(request_id=data['request_id'])
    if not created:
        if not receipt.draft_id or not autosave_scope(request):
            raise DraftConflict
        original = WritingDraft.objects.filter(pk=receipt.draft_id, **owner_filter(request)).first()
        if not original or original.revision != 1 or any(getattr(original, key) != value for key, value in fields.items()):
            raise DraftConflict
        return original

    draft = WritingDraft(**owner_filter(request), **fields, revision=1)
    draft.full_clean(exclude=('user', 'guest_key'))
    draft.save()
    receipt.draft = draft
    receipt.save(update_fields=['draft'])
    if request.user.is_authenticated:
        from incentives.services import record_event
        record_event(request.user, 'writing_draft', request=request)
    return draft
