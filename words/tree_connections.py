"""按英文词头和课内义项串起词卡、演示与练习。只存回到原课所需的线索。"""
from collections import Counter
from functools import lru_cache
from urllib.parse import parse_qs, urlsplit

from django.core.paginator import Paginator
from django.urls import reverse

from . import compounds, morphology, tree_lab, tree_lessons
from .families import load_spelling_root
from .tree_practice import get_questions

PRACTICE_KINDS = {
    'all': '混合练习', 'odd': '找出不同类', 'listen': '听音选词', 'build': '拖动构词',
    'meaning': '看词猜义', 'spell': '看中文拼单词', 'form': '词形变换',
    'homophone': '同音词辨析', 'apply': '综合应用',
    'picture': '看图拼词', 'split': '拆分复合词', 'context': '语境选词', 'transfer': '举一反三',
    'fill': '独立词形填空', 'correct': '单词纠错', 'reading': '短文里的单词家族',
    'recall': '独立写词', 'usage': '语境写词',
}

# 相同拼写可有不同用法。只有指定来源单列，其余沿用原课的释义。
# part 表示工坊里的组成词，和整个复合词的词义分开处理。
SEPARATE = {
    ('train', 'spelling'): '火车（名词）',
    ('lock', 'spelling'): '锁（名词）',
    ('test', 'spelling'): '测验（名词）',
    ('paint', 'part'): '颜料（名词）',
    ('ring', 'part'): '环',
    ('straw', 'part'): '稻草',
    ('pack', 'part'): '背包',
    ('pot', 'part'): '壶',
    ('pop', 'part'): '砰地爆开',
}


def tree_url(root, anchor='tree-panel', **params):
    return reverse('words-tree', query={'root': root, **params}, fragment=anchor)


@lru_cache(maxsize=1)
def course_index():
    # 每个词按义项分行。一个义项可有多个讲法、多个例词入口和不止一种练习。
    words = {}

    def add(en, zh, source, title, url, mode=None):
        sense = SEPARATE.get((en, source), '')
        row = words.setdefault(en, {}).setdefault(sense, {'en': en, 'glosses': [], 'links': []})
        if zh and zh not in row['glosses']:
            row['glosses'].append(zh)
        row['links'].append({'mode': mode or source, 'title': title, 'url': url})

    for group in load_spelling_root()['children']:
        for w in group['words']:
            add(w['en'], w['zh'], 'spelling', '拼写家族 · ' + group['zh'],
                tree_url('spelling', branch=group['id'], word=w['en']))
    for category in morphology.load_data()['categories']:
        for group in category['families']:
            for w in group['words']:
                add(w['en'], w['zh'], 'morphology', '词根词缀 · ' + group['form'],
                    tree_url('morphology', entry=w['id']))
    for root, name in tree_lessons.LESSON_ROOTS.items():
        for group in tree_lessons.lesson_root(root)['children']:
            for w in group['words']:
                add(w['en'], w['zh'], root, name + ' · ' + group['zh'],
                    tree_url(root, branch=group['id'], word=w['en']))

    labs, _, _ = tree_lab.load_data()
    for base, lab in labs.items():
        for route, path in lab['paths'].items():
            w = path[-1][1]
            # 词基预选一个示范，其他词精确还原原来的词缀组合或家谱变化。
            if route == ('', ''):
                route = ('re', '') if ('re', '') in lab['paths'] else lab['demo']
            result = lab['paths'][route][-1][1]['en']
            add(w['en'], w['zh'], 'lab', f'构词实验室 · {base} → {result}', tree_lab.lab_url(base, route))
    for w in compounds.get_compounds():
        url = compounds.compound_url(w['en'])
        add(w['en'], w['zh'], 'compound', f"复合词工坊 · {w['left']} + {w['right']}", url)
        for side in ('left', 'right'):
            add(w[side], w[side + '_zh'], 'part', '拼成 ' + w['en'], url, mode='compound')
    for q in get_questions():
        # 练习沿用原课义项，譬如 spell-train 复习的是“火车”。
        source = parse_qs(urlsplit(q['url']).query)['root'][0]
        add(q['word'], '', source, '练习 · ' + PRACTICE_KINDS[q['kind']],
            tree_url('practice', 'tree-workspace', kind=q['kind'], question=q['id']), mode='practice')

    for senses in words.values():
        for sense, row in senses.items():
            glosses = dict.fromkeys(part for zh in row['glosses'] for part in zh.split('；'))
            row['zh'] = sense or '；'.join(glosses)
    return words


def related_links(en, source, *, exclude=None):
    senses = course_index()[en]
    key = SEPARATE.get((en, source), '')
    links = [item for item in senses[key]['links'] if item['mode'] not in (source, exclude)]
    for other, row in senses.items():
        if other != key:
            links.append({'mode': 'explore', 'title': '另一种用法 · ' + row['zh'],
                          'url': tree_url('explore', 'tree-results', q=en)})
    return links


def compound_links(word):
    links = related_links(word['en'], 'compound')
    for part in (word['left'], word['right']):
        if any(link['mode'] != 'compound' for row in course_index()[part].values() for link in row['links']):
            links.append({'mode': 'explore', 'title': '学一学 ' + part,
                          'url': tree_url('explore', 'tree-results', q=part)})
    return links


def explore_context(query, page, stage='', stages=None):
    """一词多学的结果，每行带学段标识。只按单个英文词头取标识，不改动缓存的课程索引。"""
    from .stages import CODES, ORDER, TEXTBOOK, Stages

    stage = stage if stage in ORDER else ''
    stages = stages or Stages()
    rows = [{'stage': stages.of(en) or {'stage': 'other', 'textbook': False}, **row}
            for en, senses in course_index().items() for row in senses.values()]
    needle = query.casefold()
    scope = [row for row in rows if not needle or needle in row['en'] or needle in row['zh']]
    counts = Counter(row['stage']['stage'] for row in scope)
    # 教材和分级可以同时成立，单独计数。
    counts[TEXTBOOK] = sum(row['stage']['textbook'] for row in scope)
    matches = [row for row in scope if not stage or (row['stage']['textbook'] if stage == TEXTBOOK
                                                     else row['stage']['stage'] == stage)]
    if needle:
        matches.sort(key=lambda row: (needle != row['en'] and needle not in row['glosses'],
                                      not row['en'].startswith(needle), row['en']))
    else:
        # 没有关键词时按学段逐个列出，先按学段由低到高。
        matches = [row for row in matches if stage]
        matches.sort(key=lambda row: (ORDER.index(row['stage']['stage']), row['en']))
    filters = [{'code': code, 'label': CODES.get(code, '全部'), 'count': len(scope) if not code else counts[code]}
               for code in ('', *ORDER)]
    return {'global_query': query, 'matches': Paginator(matches, 12).get_page(page),
            'stage': stage, 'stage_filters': filters}
