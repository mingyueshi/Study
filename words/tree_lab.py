"""构词实验室。用课程已收录的变化路径做演示，只对明确讲解的误搭给出纠正。"""
import json
import re
from functools import lru_cache

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.urls import reverse

from . import morphology, pedigrees

SOURCE = settings.BASE_DIR / 'content_sources' / 'word-lab.json'


def require(ok, where):
    if not ok:
        raise ImproperlyConfigured(f'构词实验室数据异常：{where}')


def letters(value):
    return isinstance(value, str) and re.fullmatch('[a-z]+', value)


def added_suffix(parent, word, suffix):
    """核对课程标明的拼接处。这里只检查已知词例，不能由此推算一个新词是否成立。"""
    stems = {parent, parent + parent[-1]}
    if parent.endswith('e'):
        stems.add(parent[:-1])
    if parent.endswith('y'):
        stems.add(parent[:-1] + 'i')
    return any(stem + suffix == word for stem in stems)


def path_for(nodes, base, prefix, suffix, target):
    require(letters(target) and target in nodes, f'找不到目标词 {target}')
    end = nodes[target]
    steps = [('base', nodes[base])]
    if prefix and suffix:
        middle = nodes.get(end['parent'])
        require(middle and middle['parent'] == base, f'两步构词缺少中间词 {target}')
        # unhappy 先加前缀，unreadable 则从 readable 再加前缀。
        if middle['en'] == prefix + base:
            steps.extend([('prefix', middle), ('suffix', end)])
        else:
            steps.extend([('suffix', middle), ('prefix', end)])
    else:
        require(end['parent'] == base, f'父词不匹配 {target}')
        steps.append(('prefix' if prefix else 'suffix', end))
    for i, (kind, node) in enumerate(steps[1:], start=1):
        if kind == 'prefix':
            require(node['en'] == prefix + node['parent'], f'前缀不匹配 {target}')
            affix = prefix + '-'
        else:
            require(added_suffix(node['parent'], node['en'], suffix), f'后缀不匹配 {target}')
            affix = '-' + suffix
        # 复用这条路径继续变化时，当前表单不一定带着这一步的词缀。
        steps[i] = (kind, {**node, 'affix': affix})
    return steps


def affix_rows(data, lesson, key, length):
    base = lesson['base']
    rows = lesson.get(key)
    require(isinstance(rows, list) and (key == 'forms' or rows), f'{base} 的 {key}')
    for row in rows:
        require(isinstance(row, list) and len(row) == length, f'{base} 的 {key} 格式')
        prefix, suffix, target = row[:3]
        require(isinstance(prefix, str) and (not prefix or prefix in data['prefixes'])
                and isinstance(suffix, str) and (not suffix or suffix in data['suffixes']), f'{base} 的词缀')
        require(letters(target), f'{base} 的目标词')
        yield row


def add_changes(rows, nodes, paths, destinations):
    """按家谱接续单独编排的变化。用结果词定位，不把不规则形式或第二个后缀当作词缀选项。"""
    require(isinstance(rows, list), '变化列表')
    for row in rows:
        require(isinstance(row, list) and len(row) == 2, '变化格式')
        word, stage = row
        require(letters(word) and word in nodes and word not in destinations and pedigrees.chinese(stage),
                f'变化目标或步骤 {word}')
        node = nodes[word]
        parent = node['parent']
        require(parent in destinations, f'变化缺少已编排的父词 {parent}')
        if '加' in stage:
            match = re.fullmatch(r'(?:再)?加 (-[a-z]+|[a-z]+-)', stage)
            require(match, f'变化步骤的词缀格式 {word}')
            affix = match[1]
            expected = parent + affix[1:] if affix.startswith('-') else affix[:-1] + parent
            require(word == expected, f'变化步骤与拼写不符 {word}')
        steps = paths[destinations[parent]]
        paths[word] = [*steps, ('change', {**node, 'stage': stage})]
        destinations[word] = word


def validate(data):
    require(isinstance(data, dict) and data.get('schema_version') == 1, '版本')
    trees = {t['id']: t for t in pedigrees.load_data()['trees']}
    morph = {w['id']: w for cat in morphology.load_data()['categories']
             for f in cat['families'] for w in f['words']}
    for key in ('prefixes', 'suffixes'):
        values = data.get(key)
        require(isinstance(values, dict) and values and
                all(letters(k) and pedigrees.chinese(v) for k, v in values.items()), key)
    lessons = data.get('lessons')
    require(isinstance(lessons, list) and lessons, '缺少词基')
    labs = {}
    used_prefixes, used_suffixes = set(), set()
    for lesson in lessons:
        require(isinstance(lesson, dict), '词基格式')
        base = lesson.get('base')
        require(letters(base) and base in trees and base not in labs, f'词基 {base}')
        require(pedigrees.chinese(lesson.get('tip')), f'观察提示 {base}')
        nodes = {n['en']: n for n in trees[base]['nodes']}
        paths = {('', ''): [('base', nodes[base])]}
        errors = {}
        destinations = {base: ('', '')}
        for prefix, suffix, target in affix_rows(data, lesson, 'forms', 3):
            pair = (prefix, suffix)
            require(pair not in paths, f'重复的搭配 {base} {pair}')
            require(target not in destinations, f'重复目标 {target}')
            # 词根词缀树中还有家谱未列出的前缀例词，如 reread。
            ref = f'prefix-{prefix}-{target}'
            if target not in nodes and ref in morph and prefix and not suffix:
                nodes[target] = {**morph[ref], 'parent': base, 'entry': ref}
            paths[pair] = path_for(nodes, base, prefix, suffix, target)
            destinations[target] = pair
            if prefix:
                used_prefixes.add(prefix)
            if suffix:
                used_suffixes.add(suffix)
        add_changes(lesson.get('changes', []), nodes, paths, destinations)
        require(len(paths) > 1, f'没有可用的变化 {base}')
        for prefix, suffix, target, reason in affix_rows(data, lesson, 'mistakes', 4):
            pair = (prefix, suffix)
            require(pair not in paths and pair not in errors, f'重复的搭配 {base} {pair}')
            require(target in destinations and pedigrees.chinese(reason), f'错误搭配缺少可用的替代词或理由 {base}')
            errors[pair] = (destinations[target], reason)
        for steps in paths.values():
            if len(steps) == 3:
                require(steps[1][1]['en'] in destinations, f'未编排中间词 {steps[1][1]["en"]}')
        demo = lesson.get('demo')
        require(demo is None or (letters(demo) and demo in destinations and demo != base), f'示范目标 {base}')
        labs[base] = {'base': nodes[base], 'topic': trees[base]['topic'], 'tip': lesson['tip'],
                      'paths': paths, 'errors': errors, 'changes_only': not lesson['forms'],
                      'demo': destinations[demo] if demo else next(key for key in paths if key != ('', ''))}
    require('happy' in labs and labs.keys() == trees.keys(), '实验室需覆盖全部单词家谱')
    require(used_prefixes == data['prefixes'].keys() and used_suffixes == data['suffixes'].keys(),
            '有词缀没有编排示例')
    # 侧栏按主题分组，不让分批增加的词基重复生成同一主题的标题。
    return {base: labs[base] for base in trees}


@lru_cache(maxsize=1)
def load_data():
    try:
        data = json.loads(SOURCE.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise ImproperlyConfigured(f'无法读取构词实验室课程文件 {SOURCE.name}') from exc
    return validate(data), data['prefixes'], data['suffixes']


def lab_url(base, pair):
    if isinstance(pair, str):
        return reverse('words-tree', query={'root': 'lab', 'base': base, 'change': pair}, fragment='tree-workspace')
    prefix, suffix = pair
    return reverse('words-tree', query={'root': 'lab', 'prefix': prefix, 'base': base, 'suffix': suffix},
                   fragment='tree-workspace')


def selector(name, label, selected, items):
    options = [{'value': value, 'note': note,
                'title': '不加' if not value else {'prefix': value + '-', 'base': value, 'suffix': '-' + value}[name]}
               for value, note in items.items()]
    return {'name': name, 'label': label, 'note': items[selected], 'selected': selected, 'options': options}


def lab_context(request):
    labs, prefixes, suffixes = load_data()
    base = request.GET.get('base', 'happy')
    pair = (request.GET.get('prefix', ''), request.GET.get('suffix', ''))
    change = request.GET.get('change', '')
    fallback = (base not in labs or (pair[0] and pair[0] not in prefixes)
                or (pair[1] and pair[1] not in suffixes)
                or (bool(change) and (any(pair) or change not in labs[base]['paths'])))
    if fallback or not any(k in request.GET for k in ('base', 'prefix', 'suffix', 'change')):
        base = 'happy'
        demo = labs[base]['demo']
        change, pair = (demo, ('', '')) if isinstance(demo, str) else ('', demo)
    prefix, suffix = pair
    lab = labs[base]
    paths = lab['paths']
    steps = []
    for role, node in paths.get(change or pair, []):
        affix = node.get('affix', '')
        stage = '加 ' + affix if affix else node.get('stage', '词基')
        steps.append({**node, 'role': role, 'affix': affix, 'stage': stage,
                      'segments': pedigrees.spelling_segments(node)})
    correction, reason = lab['errors'].get(pair, (None, ''))
    # 换词基时，表单下面直接提示当前词基可选的组合。无脚本仍可使用服务端生成的链接。
    choices = {
        key: [{'url': lab_url(key, parts), 'word': path[-1][1]['en'], 'change': isinstance(parts, str)}
              for parts, path in item['paths'].items()]
        for key, item in labs.items()
    }
    bases = [{'en': key, 'zh': item['base']['zh'], 'topic': item['topic'], 'url': lab_url(key, item['demo'])}
             for key, item in labs.items()]
    next_index = (list(labs).index(base) + 1) % len(bases)
    return {
        'lab_base': base, 'lab_topic': lab['topic'], 'lab_bases': bases, 'lab_change': change,
        'lab_changes_only': lab['changes_only'],
        'lab_parts': [
            selector('prefix', '前缀', prefix, {'': '保留原来的开头', **prefixes}),
            selector('base', '词基', base, {item['en']: item['zh'] for item in bases}),
            selector('suffix', '后缀', suffix, {'': '保留原来的结尾', **suffixes}),
        ],
        'lab_fallback': fallback, 'lab_steps': steps, 'lab_word': steps[-1] if steps else None,
        'lab_result': 'valid' if steps else 'invalid' if reason else 'unknown',
        'lab_reason': reason, 'lab_tip': lab['tip'], 'lab_choices': choices,
        'lab_correction': {'word': paths[correction][-1][1]['en'], 'url': lab_url(base, correction)}
                          if correction is not None else None,
        'lab_mistake': lab_url(base, next(iter(lab['errors']))), 'lab_next': bases[next_index],
    }
