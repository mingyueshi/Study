"""按家谱核对字母变化。每帧只比较一个词和它的父词，平行词形各自回到原词。"""
import json
import re
from functools import lru_cache

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.urls import reverse

from . import pedigrees

SOURCE = settings.BASE_DIR / 'content_sources' / 'word-lab-demos.json'
KINDS = {'regular': '规则构词', 'spelling': '拼写调整', 'special': '特殊变化'}


def require(ok, message):
    if not ok:
        raise ImproperlyConfigured(f'构词演示数据异常：{message}')


def letters(text, mode, start=None):
    return [{'letter': char, 'mode': mode, 'origin': start + i if start is not None else None}
            for i, char in enumerate(text)]


def compare(parts, parent, target, kind):
    # 字符串表示照抄。二元组 [原字母, 新字母] 允许其中一端为空，表示增加或去掉。
    before, after = [], []
    require(isinstance(parts, list) and parts, f'{target} 缺少字母分段')
    for part in parts:
        if isinstance(part, str):
            require(re.fullmatch('[a-z]+', part), f'{target} 原样保留部分')
            after.extend(letters(part, 'keep', len(before)))
            before.extend(letters(part, 'keep'))
        else:
            require(isinstance(part, list) and len(part) == 2 and part[0] != part[1]
                    and all(isinstance(chunk, str) and re.fullmatch('[a-z]*', chunk) for chunk in part),
                    f'{target} 字母变化')
            old, new = part
            before.extend(letters(old, 'swap' if new else 'drop'))
            after.extend(letters(new, 'swap' if old else 'add'))
    require(''.join(x['letter'] for x in before) == parent and ''.join(x['letter'] for x in after) == target,
            f'{target} 字母变化与家谱不符')
    require(any(x['mode'] == 'keep' for x in after), f'{target} 需标出保留的字母')
    if kind == 'regular':
        require(all(x['mode'] == 'keep' for x in before) and parent in target, f'{target} 不能直接拼接')
    return before, after


def frame(base, node, kind, note, before, after):
    url = reverse('words-tree', query={'root': 'family', 'branch': 'family-' + base, 'word': node['en']},
                  fragment='tree-panel')
    return {'node': node, 'url': url, 'kind': kind, 'kind_name': KINDS.get(kind, '先看原词'),
            'note': note, 'before': before, 'after': after}


def validate(data):
    require(isinstance(data, dict) and set(data) == {'schema_version', 'groups'} and data['schema_version'] == 1,
            '版本或字段')
    groups = data['groups']
    require(isinstance(groups, list) and groups, '缺少演示组')
    families = {t['id']: {w['en']: w for w in t['nodes']} for t in pedigrees.load_data()['trees']}
    demos = {}
    for group in groups:
        require(isinstance(group, dict) and set(group) == {'base', 'question', 'steps'}, '分组字段')
        base, question, steps = group['base'], group['question'], group['steps']
        require(isinstance(base, str) and base in families and base not in demos, f'词基 {base}')
        require(pedigrees.chinese(question) and isinstance(steps, list) and steps, f'{base} 观察问题或步骤')
        nodes = families[base]
        frames = [frame(base, nodes[base], 'base', question, [], letters(base, 'keep'))]
        seen = {base}
        for step in steps:
            require(isinstance(step, dict) and set(step) == {'word', 'kind', 'parts', 'note'}, f'{base} 步骤字段')
            word, kind = step['word'], step['kind']
            require(isinstance(word, str) and word in nodes and word not in seen, f'{base} 目标词 {word}')
            require(isinstance(kind, str) and kind in KINDS and pedigrees.chinese(step['note']), f'{word} 类型或说明')
            node = nodes[word]
            require(node['parent'] in seen, f'{word} 缺少对照的父词')
            before, after = compare(step['parts'], node['parent'], word, kind)
            frames.append(frame(base, node, kind, step['note'], before, after))
            seen.add(word)
        url = reverse('words-tree', query={'root': 'lab', 'base': base, 'demo': base}, fragment='lab-demo')
        # 一组中可能既有规则拼接也有特殊词形，目录按最需要留意的那一步分组。
        focus = next(k for k in reversed(KINDS) if any(f['kind'] == k for f in frames))
        demos[base] = {'base': base, 'frames': frames, 'url': url, 'number': len(demos) + 1,
                       'kind_name': KINDS[focus], 'target': frames[-1]['node']['en'],
                       'length': max(map(len, seen))}
    require({d['kind_name'] for d in demos.values()} == set(KINDS.values()), '演示类型不完整')
    return demos


@lru_cache(maxsize=1)
def load_data():
    try:
        data = json.loads(SOURCE.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise ImproperlyConfigured(f'无法读取构词演示文件 {SOURCE.name}') from exc
    return validate(data)


def demo_context(request, lab):
    demos = load_data()
    base = lab['lab_base']
    selected = demos.get(base) if request.GET.get('demo') == base and not lab['lab_fallback'] else None
    items = list(demos.values())
    choices = lab['lab_choices'][base]
    return {
        'lab_demos': items, 'lab_demo': selected, 'lab_demo_start': demos.get(base, items[0]),
        'lab_demo_next': items[selected['number'] % len(items)] if selected else None,
        'lab_changes_only': all(c['change'] or c['word'] == base for c in choices),
    }
