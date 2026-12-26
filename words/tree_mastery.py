"""词汇成长的逐词证据、个人复习和课程地图。只缓存课程，不缓存学习者的记录。"""
from collections import defaultdict
from datetime import timedelta
from functools import lru_cache

from . import morphology, pedigrees
from .families import load_spelling_root
from .tree_connections import SEPARATE, tree_url
from .tree_visits import visit_catalog

MAPS = {'family': '单词家谱', 'morphology': '词根词缀', 'spelling': '拼写家族'}
WRITTEN = ('spell', 'fill', 'reading')
ASSISTED_FORMATS = ('build', 'picture', 'correct')
INTERVAL = timedelta(days=7)


def word_key(en, source):
    return en, SEPARATE.get((en, source), '')


def ability(mode):
    if mode in ASSISTED_FORMATS:
        return ''
    if mode in ('fill', 'reading'):
        return '会运用'
    return '会拼写' if mode == 'spell' else '会辨认'


def word_report(rows, today, links):
    """各题按最近一次提交倒序。区分真正输入、选择和有词块或错拼作参照的任务。"""
    exercises, records = defaultdict(list), defaultdict(list)
    for link in links.values():
        exercises[link['key']].append(link)
    for row in rows:
        link = links[row['question_id']]
        records[link['key']].append({'link': link, **row})

    monday = today - timedelta(days=today.weekday())
    new, forgotten, gaps, pending, queue = [], [], [], [], []
    words = {}
    for key, history in records.items():
        writing = [r for r in history if r['link']['mode'] in WRITTEN]
        selected = next((r for r in history if ability(r['link']['mode']) == '会辨认'), None)
        written = writing[0] if writing else None
        can_choose = selected and selected['outcome'] == 'solo'
        can_write = written and written['outcome'] == 'solo'
        badges, proof = [], []
        if can_choose:
            badges.append('会辨认')
            proof.append(selected)
        if can_write:
            badges.append('会拼写')
            proof.append(written)
            if ability(written['link']['mode']) == '会运用':
                badges.append('会运用')
            first = min((r for r in writing if r['first_solo']), key=lambda r: r['first_solo'])
            if first['first_solo'] >= monday:
                new.append(first)
        for r in proof:
            r['retained'] = r['last_day'] - r['streak_start'] >= INTERVAL
        if any(r['retained'] for r in proof):
            badges.append('记得牢')
        if history[0] not in proof:
            proof.append(history[0])
        words[key] = {'badges': badges, 'proof': proof, 'latest': history[0]}

        lost = next((r for r in history if r['outcome'] == 'miss' and r['solo_day']
                     and r['solo_day'] < r['last_day']), None)
        if lost:
            forgotten.append(lost)
        gap = can_choose and written and not can_write
        trial = None
        if gap:
            gaps.append({**written, 'choice': selected})
        elif can_choose and not written:
            trial = next((q for q in exercises[key] if q['mode'] in WRITTEN), None)
            if trial:
                pending.append({'link': trial, 'choice': selected})

        # 每个义项优先练最需要的一题，避免同一轮的其他题展示该词答案。
        retry = next((r for r in history if r['outcome'] == 'miss'), None)
        help_used = next((r for r in history if r['outcome'] == 'help'), None)
        due = next((r for r in proof if r['last_day'] <= today - INTERVAL
                    and r.get('retained') is False), None)
        if lost:
            priority, link, reason = 0, lost['link'], '隔天又答错'
        elif gap:
            priority, link, reason = 1, written['link'], '再试独立书写'
        elif retry:
            priority, link, reason = 2, retry['link'], '重练错题'
        elif help_used:
            priority, link, reason = 3, help_used['link'], '这次不用提示'
        elif trial:
            priority, link, reason = 4, trial, '验证书写'
        elif due:
            priority, link, reason = 5, due['link'], '间隔七天再测'
        else:
            continue
        queue.append({'priority': priority, 'link': link, 'reason': reason})

    new.sort(key=lambda r: r['first_solo'], reverse=True)
    queue.sort(key=lambda item: item['priority'])
    return {'new': new, 'monday': monday, 'forgotten': forgotten, 'gaps': gaps, 'pending': pending,
            'plan': queue[:10], 'words': words, 'exercises': exercises}


@lru_cache(maxsize=3)
def map_units(root):
    units = {}
    catalog = visit_catalog()

    def add(unit, title, topic, entries):
        cards = []
        for w in entries:
            params = {'entry': w['id']} if root == 'morphology' else {
                'branch': 'family-' + unit if root == 'family' else unit, 'word': w['en'],
            }
            cards.append({'word': w['en'], 'zh': w['zh'], 'key': word_key(w['en'], root),
                          'lesson': tree_url(root, **params)})
        units[unit] = {'id': unit, 'title': title, 'topic': topic, 'cards': cards, **catalog[root, unit]}

    if root == 'family':
        for tree in pedigrees.load_data()['trees']:
            add(tree['id'], tree['id'], tree['topic'], tree['nodes'])
    elif root == 'morphology':
        for category in morphology.load_data()['categories']:
            for group in category['families']:
                add('morph-' + group['id'], group['form'], category['zh'], group['words'])
    else:
        for group in load_spelling_root()['children']:
            add(group['id'], group['zh'], '共同词尾', group['words'])
    return units


def mastery_map(params, report, browsed):
    root = params.get('map')
    if root not in MAPS:
        root = 'family'
    topics = defaultdict(list)
    units = {}
    for key, unit in map_units(root).items():
        seen = (root, key) in browsed or (root == 'family' and ('lab', key) in browsed)
        results = [report['words'][w['key']] for w in unit['cards'] if w['key'] in report['words']]
        verified = sum(bool(r['badges']) for r in results)
        item = {**unit, 'seen': seen, 'verified': verified, 'tried': len(results),
                'last': max((r['latest']['last'] for r in results), default=0)}
        units[key] = item
        topics[item['topic']].append(item)
    selected = units.get(params.get('unit')) or max(units.values(), key=lambda u: (u['last'], u['seen']))
    details = []
    for card in selected['cards']:
        key = card['key']
        status = report['words'].get(key, {})
        available = report['exercises'].get(key, [])
        target = next((item['link'] for item in report['plan'] if item['link']['key'] == key), None)
        details.append({**card, **status, 'exercise': target or (available[0] if available else None)})
    return {'root': root, 'tabs': MAPS, 'selected': selected, 'details': details, 'topics': dict(topics),
            'verified': sum(u['verified'] > 0 for u in units.values()), 'count': len(units)}
