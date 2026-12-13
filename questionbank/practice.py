"""练习页与逐题判分端点。

页面 GET 渲染一组题（不带答案与解析，内嵌 JSON 给前端），作答逐题 POST
到 ``api/answer/``，由服务端按题型注册表判分并落一条记录；对错都记。
游客沿用会话键双轨，键只在 POST 写入路径生成——GET 保持零写入、零会话。

题库分普通与奥数两条轨：普通路由（``questionbank-practice``）只从普通轨
抽题，奥数路由（``questionbank-olympiad-practice``）只从奥数轨抽题并支持
``?tag=`` 主题过滤。判分端点共用，按题目 uuid 定位，不区分轨别。
"""
import json
from urllib.parse import urlencode
from uuid import UUID

from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST, require_safe

from . import records, services, wrong
from . import types as question_types
from .models import Question

MAX_BODY = 4000  # 作答是小 JSON，超限直接拒绝

AREA_CHIPS = [{'area': area, 'label': label} for area, label in Question.Area.choices]

# 各轨别的页面语境：落地页文案；具体 URL 在请求时解析（olympiad 的错题
# 本带 ?track=olympiad 过滤）。
TRACK_PAGES = {
    Question.Track.REGULAR: {
        'eyebrow': '挑战练习', 'mix_label': '全科混合挑战', 'home_label': '题库',
    },
    Question.Track.OLYMPIAD: {
        'eyebrow': '奥数挑战', 'mix_label': '奥数混合挑战', 'home_label': '奥数挑战',
    },
}


def _page_urls(track):
    if track == Question.Track.OLYMPIAD:
        return {'home_url': reverse('questionbank-olympiad'),
                'practice_url': reverse('questionbank-olympiad-practice'),
                'wrong_url': reverse('questionbank-wrong') + '?track=olympiad'}
    return {'home_url': reverse('questionbank'),
            'practice_url': reverse('questionbank-practice'),
            'wrong_url': reverse('questionbank-wrong')}


def _clean_area(value):
    return value if value in Question.Area.values else ''


def _clean_tag(value, track):
    """主题过滤只在奥数轨生效，且值须属于当前在库标签；其余忽略。"""
    if track != Question.Track.OLYMPIAD:
        return ''
    tags = {tag for tag, _ in services.tag_counts(track)}
    return value if value in tags else ''


def _practice(request, *, track, pool=None, scoped_page=None):
    page = TRACK_PAGES.get(track, TRACK_PAGES[Question.Track.REGULAR])
    page = {**page, **_page_urls(track)}
    area = _clean_area(request.GET.get('area', ''))
    tag = _clean_tag(request.GET.get('tag', ''), track)
    size = services.practice_size(request.GET.get('count'))
    mode_wrong = request.GET.get('mode') == 'wrong'
    if scoped_page:
        page.update(scoped_page)
        area = scoped_page['area']
    if mode_wrong:
        pool = services.latest_wrong_ids(records.read_scope(request), track=track, ids=pool)
    from_wrong = request.GET.get('from_wrong')
    if mode_wrong and from_wrong in ('all', track) and not page.get('mathbook_title'):
        page['wrong_url'] = wrong.book_url('' if from_wrong == 'all' else track, size,
                                           page.get('grammar_chapter'), fragment='qb-wrong')
    else:
        from_wrong = ''
    questions = services.pick_questions(area=area, track=track, count=size, ids=pool, tag=tag)
    params = {'area': area, 'tag': tag, 'count': size,
              'mode': 'wrong' if mode_wrong else '', 'from_wrong': from_wrong}

    def setting_url(**changes):
        query = urlencode({key: value for key, value in {**params, **changes}.items() if value})
        return f"{page['practice_url']}?{query}#qb-practice"

    area_choices = []
    if track == Question.Track.REGULAR and not scoped_page:
        area_choices = [
            {**item, 'url': setting_url(area=item['area']), 'selected': item['area'] == area}
            for item in [{'area': '', 'label': '全科混合'}, *AREA_CHIPS]
        ]
    tag_choices = []
    if track == Question.Track.OLYMPIAD:
        tag_choices = [{'label': '混合挑战', 'url': setting_url(tag=''), 'selected': not tag}]
        tag_choices.extend({
            'label': name, 'count': count, 'url': setting_url(tag=name), 'selected': name == tag,
        } for name, count in services.tag_counts(track))
    olympiad_context = {}
    if track == Question.Track.OLYMPIAD:
        from .olympiad import leaderboard_context
        olympiad_context = leaderboard_context(request)
    return render(request, 'questionbank/practice.html', {
        'questions': [services.client_question(question) for question in questions],
        'area': area, 'tag': tag,
        'area_label': tag or (dict(Question.Area.choices).get(area) or page['mix_label']),
        'area_choices': area_choices, 'tag_choices': tag_choices,
        'size_choices': [
            {'size': option, 'url': setting_url(count=option), 'selected': option == size}
            for option in services.SIZES
        ],
        'restart_url': setting_url(new=1),
        'size': size, 'mode_wrong': mode_wrong, 'empty_wrong': mode_wrong and not questions,
        'track': track, **page, **olympiad_context,
    })


@ensure_csrf_cookie
@never_cache
@require_safe
def page(request):
    """普通轨练习：只从普通轨抽题。"""
    return _practice(request, track=Question.Track.REGULAR)


@ensure_csrf_cookie
@never_cache
@require_safe
def olympiad_page(request):
    """奥数轨练习：只从奥数轨抽题，支持 ?tag= 主题过滤。"""
    return _practice(request, track=Question.Track.OLYMPIAD)


@ensure_csrf_cookie
@never_cache
@require_safe
def grammar_page(request, chapter_id):
    chapter, pool = services.grammar_pool(chapter_id)
    return _practice(request, track=Question.Track.REGULAR, pool=pool, scoped_page={
        'area': Question.Area.ENGLISH, 'eyebrow': '英语语法', 'home_label': '本章讲解',
        'grammar_chapter': chapter,
        'home_url': reverse('grammar', query={'chapter': chapter['id']}),
        'practice_url': reverse('questionbank-grammar-practice', args=[chapter['id']]),
        'wrong_url': reverse('questionbank-grammar-wrong', args=[chapter['id']]),
    })


@ensure_csrf_cookie
@never_cache
@require_safe
def mathbook_page(request, book, topic):
    from mathbook.exercises import practice_scope

    title, pool = practice_scope(book, topic)
    return _practice(request, track=Question.Track.REGULAR, pool=pool, scoped_page={
        'area': Question.Area.MATH, 'eyebrow': '数学教材练习', 'home_label': '数学教材',
        'mathbook_title': title, 'single_question': topic != 'mistakes',
        'home_url': reverse('mathbook-book', args=[book], fragment=topic),
        'practice_url': reverse('questionbank-mathbook-practice', args=[book, topic]),
        'wrong_url': reverse('questionbank-wrong', query={'track': Question.Track.REGULAR}),
    })


@never_cache
@require_POST
def answer(request):
    """逐题判分：校验请求形状 → 服务端判分 → 落记录 → 返回判定与解析。"""
    # 页面归属只用于识别切换账号。实际写入仍以当前会话为准。
    owner = f'user-{request.user.pk}' if request.user.is_authenticated else 'guest'
    if request.headers.get('X-Questionbank-Owner', 'guest') != owner:
        return JsonResponse({'code': 'owner_changed', 'error': '登录状态已变化，请刷新后重新练习。'}, status=409)
    if request.content_type != 'application/json' or len(request.body) > MAX_BODY:
        return JsonResponse({'error': '请求格式不正确。'}, status=400)
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeError, RecursionError):
        return JsonResponse({'error': '请求格式不正确。'}, status=400)
    if not isinstance(data, dict) or not isinstance(data.get('uuid'), str) \
            or not isinstance(data.get('given'), dict):
        return JsonResponse({'error': '请求格式不正确。'}, status=400)
    attempt_id = data.get('attempt_id')
    try:
        question_id = UUID(data['uuid'])
        if 'attempt_id' in data:
            if not isinstance(attempt_id, str):
                raise ValueError
            attempt_id = UUID(attempt_id)
    except ValueError:
        return JsonResponse({'error': '题目标识或作答标识不正确。'}, status=400)
    question = Question.objects.filter(active=True, uuid=question_id).first()
    if question is None:
        return JsonResponse({'error': '这道题不在题库里，请刷新页面后再试。'}, status=400)
    if 'revision' in data and data['revision'] != services.question_revision(question):
        return JsonResponse({'error': '这道题的内容已经更新，请重新抽题。'}, status=409)
    from incentives.services import take_awards
    try:
        with transaction.atomic():
            _, result = services.record_answer(
                question, data['given'], records.owner_filter(request), attempt_id, request=request,
            )
    except question_types.InvalidAnswer as error:
        return JsonResponse({'error': str(error)}, status=400)
    except services.AttemptConflict as error:
        return JsonResponse({'error': str(error)}, status=409)
    rewards = take_awards(request)
    if rewards:
        result['rewards'] = rewards
    return JsonResponse(result)
