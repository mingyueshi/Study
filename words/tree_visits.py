"""词以类聚的课程浏览。只保留实际课程单元标识，不保留搜索内容、网址或答题信息。"""
import json
from functools import lru_cache

from django.db import OperationalError
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from . import compounds, morphology, tree_lab, tree_lessons
from .families import load_spelling_root
from .models import TreeStudyVisit
from .tree_connections import tree_url


@lru_cache(maxsize=1)
def visit_catalog():
    """浏览上报和日历回课共用同一份课程目录。练习页由答题事件单独统计。"""
    catalog = {}
    for group in load_spelling_root()['children']:
        catalog['spelling', group['id']] = {
            'label': '拼写家族 · ' + group['zh'],
            'url': tree_url('spelling', 'tree-workspace', branch=group['id']),
        }
    for category in morphology.load_data()['categories']:
        for group in category['families']:
            branch = 'morph-' + group['id']
            catalog['morphology', branch] = {
                'label': '词根词缀 · ' + group['form'], 'url': tree_url('morphology', branch=branch),
            }
    for root, name in tree_lessons.LESSON_ROOTS.items():
        for lesson in tree_lessons.lesson_root(root)['children']:
            reference = lesson['id'].removeprefix('family-')
            catalog[root, reference] = {
                'label': name + ' · ' + lesson['zh'],
                'url': tree_url(root, 'tree-workspace', branch=lesson['id']),
            }
    for base, lesson in tree_lab.load_data()[0].items():
        catalog['lab', base] = {
            'label': '构词实验室 · ' + base, 'url': tree_lab.lab_url(base, lesson['demo']),
        }
    for word in compounds.get_compounds():
        en = word['en']
        catalog['compound', en] = {
            'label': '复合词工坊 · ' + en, 'url': compounds.compound_url(en),
        }
    return catalog


@never_cache
@require_POST
def submit_visit(request):
    if not request.user.is_authenticated:
        return JsonResponse({'error': '请重新登录后刷新页面。'}, status=401)
    if len(request.body) > 1024:
        return JsonResponse({'error': '请求过大。'}, status=413)
    try:
        data = json.loads(request.body)
        if (not isinstance(data, dict) or set(data) != {'owner', 'root', 'reference'}
                or not all(isinstance(value, str) for value in data.values())):
            raise ValueError
        root, reference = data['root'], data['reference']
        if (root, reference) not in visit_catalog():
            raise ValueError
    except (ValueError, RecursionError):
        return JsonResponse({'error': '请刷新页面后重新打开课程。'}, status=400)
    if data['owner'] != f'user-{request.user.pk}':
        return JsonResponse({'error': '账号已切换，请刷新页面。'}, status=409)
    day = timezone.localdate()
    try:
        # 数据库唯一约束保证重试、同一账号的多个标签页或设备不会重复计数。
        TreeStudyVisit.objects.get_or_create(user=request.user, day=day, root=root, reference=reference)
    except OperationalError:
        return JsonResponse({'error': '暂时无法保存，请重试。'}, status=503)
    return JsonResponse({'day': day, 'root': root, 'reference': reference})
