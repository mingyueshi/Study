"""对应词：校验人工编排的成对关系，只随页面提供给词卡标注和对照页。"""
import copy
import json
import re
from functools import lru_cache

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

SOURCE = settings.BASE_DIR / 'content_sources' / 'scene-english' / 'counterparts.json'
SIDES = ('from', 'to')
GROUP_FIELDS = {'id', 'zh', 'emoji', 'note', 'from', 'to', 'pairs'}
SIDE_FIELDS = {'en', 'ipa', 'zh', 'emoji', 'tag'}


def require(condition, message):
    if not condition:
        raise ImproperlyConfigured(f'对应词数据异常：{message}')


def text(value):
    return isinstance(value, str) and bool(value.strip()) and not re.search(r'[<>"\r\n]', value)


def validate_side(side, message):
    require(isinstance(side, dict) and {'en', 'ipa', 'zh'} <= set(side) <= SIDE_FIELDS, f'词的格式：{message}')
    require(isinstance(side['en'], str) and re.fullmatch(r'[a-z]+(?:-[a-z]+)*', side['en']), f'拼写：{message}')
    require(isinstance(side['ipa'], str) and re.fullmatch(r'/[^/\s<>"]+/', side['ipa']), f'音标：{message}')
    require(text(side['zh']) and re.search(r'[\u4e00-\u9fff]', side['zh']), f'释义：{message}')
    if 'emoji' in side:
        require(text(side['emoji']) and len(side['emoji']) <= 10, f'图示：{message}')
    if 'tag' in side:
        require(isinstance(side['tag'], str) and re.fullmatch(r'[0-9A-Za-z]{1,8}', side['tag']), f'缩写：{message}')


def validate(data):
    require(isinstance(data, dict) and data.get('schema_version') == 1, '版本')
    groups = data.get('groups')
    require(isinstance(groups, list) and groups, '缺少对应组')
    group_ids, pairs_seen = set(), set()
    for group in groups:
        require(isinstance(group, dict) and set(group) == GROUP_FIELDS, '对应组的字段')
        gid = group['id']
        require(isinstance(gid, str) and re.fullmatch(r'[a-z]+(?:-[a-z]+)*', gid) and gid not in group_ids,
                f'对应组 ID 无效或重复：{gid}')
        group_ids.add(gid)
        for field in ('zh', 'emoji', 'note', 'from', 'to'):
            require(text(group[field]), f'对应组 {gid} 的 {field}')
        require(group['from'] != group['to'], f'对应组两侧名称相同：{gid}')
        pairs = group['pairs']
        require(isinstance(pairs, list) and len(pairs) >= 2, f'对应组至少两组对应：{gid}')
        group_sources = set()
        for index, pair in enumerate(pairs, 1):
            label = f'{gid} 第 {index} 组'
            require(isinstance(pair, dict) and {'from', 'to'} <= set(pair) <= {'from', 'to', 'note'}, f'对应的字段：{label}')
            for key in SIDES:
                validate_side(pair[key], f'{label} 的 {key}')
            require('note' not in pair or text(pair['note']), f'对应说明：{label}')
            source, target = (pair[key]['en'].lower() for key in SIDES)
            require(source not in group_sources, f'同一个词对应多次：{gid} {source}')
            require((source, target) not in pairs_seen, f'对应重复：{source} → {target}')
            group_sources.add(source)
            pairs_seen.add((source, target))


@lru_cache(maxsize=1)
def load_groups():
    data = json.loads(SOURCE.read_text(encoding='utf-8'))
    validate(data)
    return data['groups']


def counterpart_groups():
    """侧栏对照入口；每次给新对象，页面状态不共用缓存里的数据。"""
    return copy.deepcopy(load_groups())


def build_rows(groups):
    """词头（小写）→ 对应行。同名的对应（chicken → chicken）只标一次并指向右侧。"""
    rows = {}
    for group in groups:
        for pair in group['pairs']:
            for matched, other, label in ((pair['from'], pair['to'], group['to']), (pair['to'], pair['from'], group['from'])):
                if matched['en'].lower() == other['en'].lower() and label == group['from']:
                    continue
                rows.setdefault(matched['en'].lower(), []).append(
                    {'group': group['id'], 'label': label, 'side': other})
    return rows


def add_counterparts(state):
    """原词卡只挂对应行。对应词不建学习目标，不进掌握、连读队列和奖励。"""
    groups = counterpart_groups()
    rows = build_rows(groups)
    for word in state['words']:
        if word['en'].lower() in rows:
            word['counterparts'] = rows[word['en'].lower()]
    state['counterparts'] = groups
