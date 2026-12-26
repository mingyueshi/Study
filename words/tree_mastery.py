"""词汇成长的逐词证据、个人复习和课程地图。只缓存课程，不缓存学习者的记录。"""
import re
from collections import defaultdict
from datetime import timedelta
from functools import lru_cache

from . import morphology, pedigrees
from .families import load_spelling_root
from .tree_connections import SEPARATE, tree_url
from .tree_reading import get_passages
from .tree_review import by_id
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


@lru_cache(maxsize=1)
def visible_words():
    """个人清单允许从任意一题开始。题面、提示、答后讲解都可能给出另一题的拼写。"""
    questions = by_id()
    passages = get_passages()
    index = {}
    for qid, q in questions.items():
        parts = [q.get(field, '') for field in (
            'word', 'prompt', 'target', 'base', 'typo', 'hint', 'hint2', 'formation',
            'answer', 'speech', 'explanation', 'contrast', 'alt',
        )]
        parts.extend(q['choices'])
        parts.extend(q.get('reasons', ()))
        parts.extend(questions[origin]['word'] for origin in q.get('origins', ()))
        if q.get('passage'):
            passage = passages[q['passage']]
            parts.append(passage['title'])
            for line in passage['lines']:
                parts.append(questions[line['question']]['target'] if line['question'] else line['en'])
        index[qid] = frozenset(re.findall('[a-z]+', ' '.join(parts).lower()))
    return index


def personal_plan(queue):
    """先按复习需要选题，再从全部候选补足十题。冲突的词留到下一轮。"""
    plan, targets, shown = [], set(), set()
    for item in sorted(queue, key=lambda item: item['priority']):
        link = item['link']
        words = visible_words()[link['id']]
        if link['word'] in shown or targets.intersection(words):
            continue
        targets.add(link['word'])
        shown.update(words)
        plan.append(item)
        if len(plan) == 10:
            break
    return plan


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
    words, tomorrow = {}, []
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
        # 保留最近选择与书写各自的题型、日期和结果，拼块或改错不覆盖它们。
        for row in (selected, written, history[0]):
            if row and row not in proof:
                proof.append(row)
        words[key] = {'badges': badges, 'proof': proof, 'latest': history[0]}

        lost = next((r for r in history if r['outcome'] == 'miss' and r['solo_day']
                     and r['solo_day'] < r['last_day']), None)
        if lost:
            forgotten.append(lost)
        gap = can_choose and written and not can_write
        trial = None
        if gap:
            gaps.append({**written, 'choice': selected})
        elif not written and (can_choose or (not selected and history[0]['outcome'] == 'solo')):
            trial = next((q for q in exercises[key] if q['mode'] in WRITTEN), None)
            if trial and can_choose:
                pending.append({'link': trial, 'choice': selected})

        # 同日先看过本义项的答案、再独写成功，隔天可不看词名重测。
        # 比较服务端顺序，不能因先写后选就要求再写。复测本身不改变七天规则。
        retest = can_write and not written['retained'] and any(
            r['last_day'] == written['last_day'] and r['day_first'] < written['last'] for r in history
        )
        if retest and written['last_day'] == today:
            tomorrow.append(written)

        # 每个义项只推荐一道题。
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
        elif retest and written['last_day'] < today:
            priority, link, reason = 4, written['link'], '隔天再写一次'
        elif trial:
            priority, link, reason = 5, trial, '选对了，再写一遍' if can_choose else '试着自己拼出来'
        elif due:
            priority, link, reason = 6, due['link'], '间隔七天再测'
        else:
            continue
        blind = link['mode'] in WRITTEN and history[0]['last_day'] < today
        queue.append({'priority': priority, 'link': link, 'reason': reason, 'blind': blind})

    new.sort(key=lambda r: r['first_solo'], reverse=True)
    plan = personal_plan(queue)
    return {'new': new, 'monday': monday, 'forgotten': forgotten, 'gaps': gaps, 'pending': pending,
            'plan': plan, 'retest': [item for item in plan if item['blind']], 'tomorrow': tomorrow,
            'words': words, 'exercises': exercises}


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


@lru_cache(maxsize=1)
def map_keys():
    # 同一义项可以出现在多棵树或多张图里。只有课程目录可跨账号复用。
    return {root: frozenset(card['key'] for unit in map_units(root).values() for card in unit['cards'])
            for root in MAPS}


def mastery_map(params, report, browsed):
    root = params.get('map')
    if root not in MAPS:
        root = 'family'
    topics = defaultdict(list)
    units = {}
    exercises = report['exercises']
    available = {key for key, links in exercises.items() if any(ability(q['mode']) for q in links)}
    verified = {key for key, status in report['words'].items() if status['badges']}

    def counts(keys):
        return {'total': len(keys), 'available': len(keys & available), 'verified': len(keys & verified)}

    for key, unit in map_units(root).items():
        seen = (root, key) in browsed or (root == 'family' and ('lab', key) in browsed)
        results = [report['words'][w['key']] for w in unit['cards'] if w['key'] in report['words']]
        item = {**unit, **counts({w['key'] for w in unit['cards']}), 'seen': seen, 'tried': len(results),
                'last': max((r['latest']['last'] for r in results), default=0)}
        units[key] = item
        topics[item['topic']].append(item)
    selected = units.get(params.get('unit')) or max(units.values(), key=lambda u: (u['last'], u['seen']))
    details = []
    for card in selected['cards']:
        key = card['key']
        status = report['words'].get(key, {})
        options = [q for q in exercises.get(key, ()) if ability(q['mode'])]
        target = next((item['link'] for item in report['plan'] if item['link'] in options), None)
        if not target:
            target = next((q for q in options if q['mode'] in WRITTEN), options[0] if options else None)
        if key not in available:
            state = 'unavailable'
        elif key in verified:
            state = 'verified'
        elif status:
            state = 'tried'
        else:
            state = 'ready'
        details.append({**card, **status, 'state': state, 'exercise': target})
    keys = map_keys()
    return {'root': root, 'tabs': MAPS, 'selected': selected, 'details': details, 'topics': dict(topics),
            'totals': counts(keys[root]), 'overall': counts(set().union(*keys.values())),
            'verified': sum(u['verified'] > 0 for u in units.values()), 'count': len(units)}
