"""英语单词思维导图共用一份课程和已有专题的本地实景照片。"""
import json
import re

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.validators import URLValidator
from django.shortcuts import render
from django.templatetags.static import static
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

SOURCE = settings.BASE_DIR / 'content_sources' / 'english-mind-maps.json'
MAP_SIZES = {'take': 6, 'school': 8, 'happy': 8}
SCHOOL_WORDS = ('teacher', 'student', 'read', 'write', 'book', 'notebook', 'classroom', 'library')
MAP_FIELDS = ('id', 'en', 'zh', 'ipa', 'question')
NODE_FIELDS = ('id', 'en', 'zh', 'ipa', 'group', 'hint', 'note', 'sentence', 'translation', 'photo')
PHOTO_FIELDS = ('alt', 'author', 'url', 'license', 'license_url')
KEY = r'[a-z][a-z0-9-]*'
https_url = URLValidator(schemes=['https'])


def require(condition, message):
    if not condition:
        raise ImproperlyConfigured(f'英语单词思维导图数据异常：{message}')


def check_fields(item, fields, location):
    require(isinstance(item, dict), location)
    for field in fields:
        value = item.get(field)
        require(isinstance(value, str) and value.strip() and not re.search(r'[<>\r\n]', value),
                f'{location} 的 {field}')


def read_json(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise ImproperlyConfigured(f'无法读取英语单词思维导图课程文件 {path.name}') from exc


def resolve_photo(ref, manifests):
    require(re.fullmatch(f'{KEY}/{KEY}', ref), f'照片引用 {ref}')
    topic, key = ref.split('/')
    if topic not in manifests:
        manifests[topic] = read_json(SOURCE.with_name(f'english-{topic}-photos.json'))
    manifest = manifests[topic]
    require(isinstance(manifest, dict), f'{topic} 照片清单')
    item = manifest.get(key)
    check_fields(item, ('file', *PHOTO_FIELDS), f'照片 {ref}')
    filename = item['file']
    require(re.fullmatch(r'[a-zA-Z0-9_-]+\.(?:jpe?g|webp|png)', filename), f'照片文件名 {ref}')
    src = f'english_{topic.replace("-", "_")}/photos/{filename}'
    require((SOURCE.parents[1] / 'static' / src).is_file(), f'缺少本地照片 {src}')
    try:
        for field in ('url', 'license_url'):
            https_url(item[field])
    except ValidationError as exc:
        raise ImproperlyConfigured(f'思维导图照片 {ref} 需要 HTTPS 出处和许可链接') from exc
    return {'src': static(src), **{field: item[field] for field in PHOTO_FIELDS}}


def validate(data):
    """检查深链接和练习依赖的节点身份，返回可直接渲染、序列化的数据。"""
    require(isinstance(data, list) and len(data) == len(MAP_SIZES), '导图数量')
    manifests, maps = {}, []
    for chart, (key, size) in zip(data, MAP_SIZES.items()):
        check_fields(chart, MAP_FIELDS, key)
        require(chart['id'] == key and chart['en'].casefold() == key, f'中心词 {key}')
        rows = chart.get('nodes')
        require(isinstance(rows, list) and len(rows) == size, f'{key} 需要 {size} 个分支')
        if key == 'school':
            patterns = chart.get('patterns')
            pairs = {f'{verb}-{obj}' for verb in ('read', 'write') for obj in ('book', 'notebook')}
            require(isinstance(patterns, dict) and set(patterns) == pairs, 'School 需要四种动宾搭配')
            for pair, pattern in patterns.items():
                check_fields(pattern, ('phrase', 'activity', 'explanation'), f'School {pair}')
                require(pair.split('-')[1] in pattern['phrase'].split(), f'School {pair} 缺少物品名')
        nodes, ids, words = [], set(), set()
        for index, row in enumerate(rows):
            check_fields(row, NODE_FIELDS, f'{key} 分支 {index + 1}')
            node_id, word = row['id'], row['en'].strip().casefold()
            require(re.fullmatch(KEY, node_id) and node_id not in ids, f'{key} 分支 ID 无效或重复：{node_id}')
            require(word not in words, f'{key} 重复英文选项：{word}')
            require(re.search('[一-龥]', row['hint']) and not re.search('[A-Za-z]', row['hint']),
                    f'{key}/{node_id} 需要中文提示')
            if key == 'school':
                require(node_id == word == SCHOOL_WORDS[index], f'School 造句位置 {index + 1}')
            ids.add(node_id)
            words.add(word)
            nodes.append({**row, 'photo': resolve_photo(row['photo'], manifests)})
        maps.append({**chart, 'nodes': nodes})
    return maps


@never_cache
@require_GET
def page(request):
    maps = validate(read_json(SOURCE))
    key, node_id = request.GET.get('map', 'take'), request.GET.get('node')
    current = next((chart for chart in maps if chart['id'] == key), maps[0])
    selected = None
    if node_id and key == current['id']:
        selected = next((row for row in current['nodes'] if row['id'] == node_id), None)
    return render(request, 'words/mind_maps.html', {
        'study_area': 'english', 'maps': maps, 'current': current, 'selected': selected,
    })
