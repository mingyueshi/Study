"""世界文化遗产专题：首页名录、遗产详情、地球仪与猜遗产竞猜。

名录页与详情页是纯只读浏览（GET 零写入零会话）；竞猜判分在前端展示，每题由
``report`` 上报一次，服务端按确定性题池复核并重算对错后落一条作答记录。地球仪
数据经 ``json_script`` 注入模板，前端与后端共用同一份 sites.json，不另维护副本。
"""
import hashlib
import json
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST, require_safe

from . import heritage
from .heritage import KIND_LABELS

STUDY_CONTEXT = {
    'study_area': 'interdisciplinary',
    'study_label': '世界文化遗产',
}


def _coordinates(site):
    """经纬度中文文案，如「北纬 40.4° · 东经 116.1°」。"""
    lat, lng = site['lat'], site['lng']
    lat_text = f"{'北' if lat >= 0 else '南'}纬 {abs(lat):.1f}°"
    lng_text = f"{'东' if lng >= 0 else '西'}经 {abs(lng):.1f}°"
    return f'{lat_text} · {lng_text}'


def _site_view(site):
    """模板视图字段：类型中文名 + UNESCO 档案页链接（需联网）+ 坐标文案 + 图库
    （数据里首条通常与主图相同，展示时跳过重复，避免详情页出现两张一样的照片）。"""
    ref = site.get('unesco_ref')
    image = site.get('image')
    return {**site, 'kind_label': KIND_LABELS[site['kind']],
            'unesco_url': f'https://whc.unesco.org/en/list/{ref}/' if ref else None,
            'coordinates': _coordinates(site),
            'gallery': [item for item in site.get('images', []) if item['src'] != image]}


@ensure_csrf_cookie
@never_cache
@require_safe
def index(request):
    kind, area, match = heritage.filters_from_query(request.GET.get('kind'), request.GET.get('area'))
    sites = [site for site in heritage.ordered_sites() if match(site)]
    featured = [site for site in sites if site['depth'] == 'featured']
    brief = [site for site in sites if site['depth'] == 'brief']
    data = heritage.load_data()
    return render(request, 'heritages/index.html', {
        **STUDY_CONTEXT,
        'about': data['about'],
        'featured': [_site_view(site) for site in featured],
        'brief': [_site_view(site) for site in brief],
        'total': len(sites),
        'counts': {
            'all': len(data['sites']),
            'china': sum(1 for site in data['sites'] if site['country'] == '中国'),
            'world': sum(1 for site in data['sites'] if site['country'] != '中国'),
            'culture': sum(1 for site in data['sites'] if site['kind'] == 'culture'),
            'nature': sum(1 for site in data['sites'] if site['kind'] == 'nature'),
            'mixed': sum(1 for site in data['sites'] if site['kind'] == 'mixed'),
        },
        'kind': kind, 'area': area,
        'kind_labels': KIND_LABELS,
    })


@never_cache
@require_safe
def site_detail(request, site_id):
    from django.http import Http404

    site = heritage.site_index().get(site_id)
    if site is None:
        raise Http404('没有这处遗产。')
    prev_id, next_id = heritage.neighbour_ids(site_id)
    index_by_id = heritage.site_index()
    links = []
    if site.get('civ'):
        links.append({'href': f'/history/timeline/civilization.html?civilization={site["civ"]}',
                      'label': '在世界文明巡礼里读它所属的文明 →'})
    if site.get('poetry_place'):
        links.append({'href': f'/poetry/map/?place={site["poetry_place"]}',
                      'label': '到诗词地图看这里的诗 →'})
    nearby = [other for other in heritage.ordered_sites()
              if other['id'] != site_id and other['country'] == site['country']][:4]
    if len(nearby) < 2:
        nearby = [other for other in heritage.ordered_sites()
                  if other['id'] != site_id and other['kind'] == site['kind']][:4]
    return render(request, 'heritages/site_detail.html', {
        **STUDY_CONTEXT,
        'site': _site_view(site),
        'prev': index_by_id[prev_id], 'next': index_by_id[next_id],
        'links': links,
        'nearby': [_site_view(other) for other in nearby],
    })


@ensure_csrf_cookie
@never_cache
@require_safe
def globe(request):
    sites = heritage.load_data()['sites']
    payload = [{'id': site['id'], 'name': site['name'], 'kind': site['kind'],
                'country': site['country'], 'lat': site['lat'], 'lng': site['lng'],
                'emoji': site.get('emoji', ''), 'blurb': site.get('blurb', ''),
                'detail': site['depth'] == 'featured' or None}
               for site in sites]
    return render(request, 'heritages/globe.html', {
        **STUDY_CONTEXT,
        'sites': payload,
        'total': len(payload),
        'kind_labels': KIND_LABELS,
        'featured': sum(1 for site in sites if site['depth'] == 'featured'),
        'three_map_url': _versioned_static('study_topics/geo-map/assets/vendor/three-map.js'),
        'world_geo_url': _versioned_static('study_topics/geo-map/world-geo.js'),
        'geometry_url': _versioned_static('study_topics/geo-map/world-3d-geometry.js'),
    })


@lru_cache(maxsize=8)
def _versioned_static(relative):
    """geo-map 共用的 vendor/边界数据：按内容 sha256 前 8 位发 ?v=，防强缓存。
    geo-map 再生成这些文件时需手动核对版本是否变化（见 static/heritages/README）。"""
    from django.contrib.staticfiles.storage import staticfiles_storage

    absolute = Path(settings.BASE_DIR) / 'static' / relative
    digest = hashlib.sha256(absolute.read_bytes()).hexdigest()[:8]
    return f'{staticfiles_storage.url(relative)}?v={digest}'


@ensure_csrf_cookie
@never_cache
@require_safe
def quiz(request):
    from .records import read_scope

    pool = heritage.quiz_pool()
    scope = read_scope(request)
    asked = correct = 0
    if scope is not None:
        from .models import HeritageAnswer

        rows = HeritageAnswer.objects.filter(**scope)
        asked, correct = rows.count(), rows.filter(correct=True).count()
    return render(request, 'heritages/quiz.html', {
        **STUDY_CONTEXT,
        'pool': [{'id': site['id'], 'name': site['name'], 'emoji': site.get('emoji', ''),
                  'clue': site['clue'], 'kind': site['kind'], 'country': site['country']}
                 for site in pool],
        'pool_size': len(pool),
        'asked': asked, 'correct': correct,
        'kind_labels': KIND_LABELS,
    })


@never_cache
@require_POST
def report(request):
    """逐题上报竞猜结果：服务端按确定性题池复核并重算对错，不信任前端结论。"""
    from .models import HeritageAnswer
    from .records import owner_filter

    if request.content_type != "application/json" or len(request.body) > 2000:
        return JsonResponse({"error": "请求格式不正确。"}, status=400)
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeError, RecursionError):
        return JsonResponse({"error": "请求格式不正确。"}, status=400)
    site_id, chosen = (data.get(key) for key in ("site", "chosen"))
    if not isinstance(data, dict) or not all(isinstance(value, str) for value in (site_id, chosen)):
        return JsonResponse({"error": "请求格式不正确。"}, status=400)
    pool_ids = heritage.quiz_pool_ids()
    options = data.get("options")
    if site_id not in pool_ids or chosen not in pool_ids \
            or not isinstance(options, list) or len(options) != 4 \
            or not all(isinstance(option, str) and option in pool_ids for option in options) \
            or len(set(options)) != 4 or site_id not in options or chosen not in options:
        return JsonResponse({"error": "这道题不在练习范围，请刷新页面后再试。"}, status=400)
    answer = HeritageAnswer.objects.create(
        site=site_id, chosen=chosen[:60],
        correct=chosen == site_id, **owner_filter(request),
    )
    if request.user.is_authenticated and answer.correct:
        from incentives.services import record_event
        record_event(request.user, "heritage_correct", request=request)
    from incentives.services import take_awards
    rewards = take_awards(request)
    return JsonResponse({"ok": True} | ({"rewards": rewards} if rewards else {}))
