import json
import urllib.parse

from django import forms
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.http import Http404
from django.shortcuts import render
from django.views.decorators.http import require_safe

# 实景照片只允许维基共享图床；延伸资料域名逐站验证可达后登记（2026-11-29）。
IMAGE_PREFIXES = (
    'https://thumb.wikimedia.org/wikipedia/commons/thumb/',
    'https://upload.wikimedia.org/wikipedia/commons/',
)
RESOURCE_HOSTS = frozenset({
    'zh.wikipedia.org', 'commons.wikimedia.org',
    'www.grandcanalmuseum.cn', 'www.djy517.com', 'www.dpm.org.cn',
})


def _validate_media(course):
    for work in course['works']:
        wid = work['id']
        if not work.get('image', '').startswith(IMAGE_PREFIXES) or '?' in work['image']:
            raise ImproperlyConfigured(f'{wid} 的实景照片链接不合法。')
        gallery = work.get('gallery') or []
        if not 3 <= len(gallery) <= 5:
            raise ImproperlyConfigured(f'{wid} 的图库规模不在 3—5 张之间。')
        for item in gallery:
            if not item.get('src', '').startswith(IMAGE_PREFIXES) or '?' in item['src']:
                raise ImproperlyConfigured(f'{wid} 的图库图片链接不合法。')
            if not item.get('page', '').startswith('https://commons.wikimedia.org/wiki/'):
                raise ImproperlyConfigured(f'{wid} 的图库出处链接不合法。')
        facts = work.get('facts') or []
        if not 3 <= len(facts) <= 4:
            raise ImproperlyConfigured(f'{wid} 的数字与事实数量不合法。')
        resources = work.get('resources') or []
        if not 1 <= len(resources) <= 4:
            raise ImproperlyConfigured(f'{wid} 的延伸资料数量不合法。')
        for item in resources:
            parts = urllib.parse.urlsplit(item.get('url', ''))
            if parts.scheme != 'https' or parts.hostname not in RESOURCE_HOSTS:
                raise ImproperlyConfigured(f'{wid} 的延伸资料链接不在白名单：{item.get("url", "")[:60]}')


class ComparisonForm(forms.Form):
    left = forms.ChoiceField(label='第一项工程')
    right = forms.ChoiceField(label='第二项工程')

    def __init__(self, works, *args, **kwargs):
        super().__init__(*args, **kwargs)
        choices = [(work['id'], work['name']) for work in works]
        for field in self.fields.values():
            field.choices = choices

    def clean(self):
        values = super().clean()
        if values.get('left') and values['left'] == values.get('right'):
            self.add_error('right', '请选择两项不同的工程，再看看它们的做法有什么不同。')
        return values


@require_safe
def great_works(request, work_id=None):
    source = settings.BASE_DIR / 'content_sources' / 'great-works.json'
    course = json.loads(source.read_text(encoding='utf-8'))
    if course['schema_version'] != 3:
        raise ImproperlyConfigured('伟大工程的数据版本不受支持。')
    _validate_media(course)
    by_id = {work['id']: work for work in course['works']}
    trails = [
        {**trail, 'works': [by_id[key] for key in trail['ids']]}
        for trail in course['trails']
    ]
    context = {'study_area': 'interdisciplinary', 'course': course, 'trails': trails}
    if work_id is not None:
        if work_id not in by_id:
            raise Http404('没有这份工程档案。')
        context['work'] = by_id[work_id]
        route = [work for trail in trails for work in trail['works']]
        index = route.index(context['work'])
        context['next_work'] = route[index + 1] if index + 1 < len(route) else None
    else:
        defaults = {'left': 'zhaozhou-bridge', 'right': 'hzmb'}
        query = request.GET if 'left' in request.GET or 'right' in request.GET else None
        form = ComparisonForm(course['works'], data=query, initial=defaults)
        context['form'] = form
        if not form.is_bound or form.is_valid():
            pair = form.cleaned_data if form.is_bound else defaults
            context['left'], context['right'] = by_id[pair['left']], by_id[pair['right']]
    return render(request, 'study_topics/great_works.html', context)
