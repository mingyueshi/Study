"""当前账号的词汇成长报告。按题汇总完整作答史，浏览始终单列。"""
from calendar import Calendar
from collections import Counter, defaultdict
from datetime import date, timedelta
from functools import lru_cache
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Max, Min, OuterRef, Q, Subquery
from django.db.models.functions import Coalesce
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from .models import TreeReviewAttempt, TreeStudyVisit
from .pedigrees import load_data as load_pedigrees
from .tree_connections import PRACTICE_KINDS, tree_url
from .tree_mastery import WRITTEN, mastery_map, usage_pairs, word_key, word_report
from .tree_practice import answer_mode
from .tree_recall import RECALL_MODES
from .tree_review import by_id
from .tree_skills import SKILLS
from .tree_visits import visit_catalog

OUTCOMES = ('miss', 'help', 'solo')
LABELS = {'miss': '仍需重练', 'help': '提示后答对', 'solo': '独立答对'}


def selected_day(value, today):
    try:
        day = date.fromisoformat(value)
    except ValueError:
        return today
    return day if day.isoformat() == value and 1900 <= day.year and day <= today else today


@lru_cache(maxsize=1)
def question_index():
    # 只在原课是单词家谱时归入相应家谱，避免把同形异义的拼写题算在内。
    links, families, transfers = {}, defaultdict(list), defaultdict(list)
    for qid, q in by_id().items():
        params = parse_qs(urlsplit(q['url']).query)
        mode = answer_mode(q)
        links[qid] = {
            'id': qid, 'word': q['word'], 'kind': PRACTICE_KINDS[q['kind']], 'skill': q['skill'],
            'key': word_key(q['word'], params['root'][0]), 'mode': mode, 'is_writing': mode in WRITTEN,
            'activity': RECALL_MODES.get(q.get('recall_mode'), PRACTICE_KINDS[q['kind']]),
            'url': tree_url('practice', 'tree-workspace', kind=q['kind'], question=qid),
            'lesson': q['url'],
        }
        if params['root'][0] == 'family':
            families[params['branch'][0].removeprefix('family-')].append(qid)
        for origin in q.get('origins', ()):
            transfers[origin].append(qid)
    return links, families, transfers


def attempt_totals(user, today, links):
    """数据库只返回每题一行。同一天反复作答以服务端追加顺序为准。"""
    history = TreeReviewAttempt.objects.filter(user=user, day__lte=today)
    # 通过账号、题号、主键索引定位最后一次中断之后的首个独立答对。
    same = history.filter(question_id=OuterRef('question_id'))
    # 同日可能先选、再写、再选。保留本题最近作答日的首个事件，按主键还原先后。
    latest_day = same.order_by('-pk').values('day')[:1]
    day_first = same.filter(day=Subquery(latest_day)).order_by('pk').values('pk')[:1]
    interruption = history.filter(question_id=OuterRef(OuterRef('question_id'))).exclude(
        outcome='solo').order_by('-pk').values('pk')[:1]
    streak = same.filter(pk__gt=Coalesce(Subquery(interruption), 0), outcome='solo').order_by('pk')
    current = today - timedelta(days=6)
    previous = today - timedelta(days=13)
    fields = {f'last_{key}': Max('pk', filter=Q(outcome=key)) for key in OUTCOMES}
    for period, dates in [('now', Q(day__gte=current)), ('before', Q(day__gte=previous, day__lt=current))]:
        for key in OUTCOMES:
            fields[f'{period}_{key}'] = Count('pk', filter=dates & Q(outcome=key))
        # 朗读失败后自动显示提示的作答单列说明原因，仍按原结果计入。
        fields[f'{period}_aided'] = Count('pk', filter=dates & Q(hint_source='speech'))
    rows = history.filter(question_id__in=links).values('question_id').annotate(
        first=Min('pk'), first_solo_id=Min('pk', filter=Q(outcome='solo')),
        last=Max('pk'), last_day=Max('day'), day_first=Subquery(day_first),
        solo_day=Max('day', filter=Q(outcome='solo')),
        first_solo=Min('day', filter=Q(outcome='solo')), streak_start=Subquery(streak.values('day')[:1]),
        **fields,
    ).order_by('-last')
    return [{**row, 'outcome': next(k for k in OUTCOMES if row['last_' + k] == row['last'])} for row in rows]


def first_usage_stats(rows, links, attempts):
    """按义项只计第一次独立拼对之后的首次换句。日历选择和重练都不改变首答。"""
    by_question = {row['question_id']: row for row in rows}
    starts = {}
    for qid, target in usage_pairs(links).items():
        if qid in by_question and (start := by_question[qid]['first_solo_id']):
            usage_id = target['id']
            starts[usage_id] = min(start, starts.get(usage_id, start))

    solo = total = 0
    repeated = Q()
    for qid, start in starts.items():
        row = by_question.get(qid)
        if not row or row['last'] < start:
            continue
        total += 1
        if row['first'] > start:
            solo += row['first'] == row['first_solo_id']
        else:
            # 拼对前也练过这道语境题，只对这类题批量重取分界线后的首答。
            repeated |= Q(question_id=qid, pk__gt=start)
    if repeated:
        firsts = attempts.filter(repeated).values('question_id').annotate(
            first=Min('pk'), first_solo_id=Min('pk', filter=Q(outcome='solo')))
        solo += sum(row['first'] == row['first_solo_id'] for row in firsts)
    return {'solo': solo, 'total': total, 'rate': round(solo * 100 / total, 1) if total else None}


def week(start, values):
    total = sum(values[key] for key in OUTCOMES)
    return {'start': start, 'end': start + timedelta(days=6), 'total': total, 'solo': values['solo'],
            'aided': values['aided'],
            'rate': round(values['solo'] * 100 / total, 1) if total else None}


def progress_overview(rows, today, links):
    now, before = Counter(), Counter()
    skills, latest = {}, {}
    errors = {key: [] for key in OUTCOMES}
    for row in rows:
        qid = row['question_id']
        link = links[qid]
        outcome = row['outcome']
        latest[qid] = outcome
        if row['last_miss']:
            errors[outcome].append(link)
        counts = Counter()
        for key in OUTCOMES:
            now[key] += row['now_' + key]
            before[key] += row['before_' + key]
            counts[key] = row['now_' + key] + row['before_' + key]
        now['aided'] += row['now_aided']
        before['aided'] += row['before_aided']
        if not counts.total():
            continue
        key = link['skill']
        if key not in skills:
            skills[key] = {'name': SKILLS[key][0], 'counts': Counter(), 'state': outcome, 'example': link}
        skill = skills[key]
        skill['counts'].update(counts)
        if OUTCOMES.index(outcome) < OUTCOMES.index(skill['state']):
            skill.update(state=outcome, example=link)
    for skill in skills.values():
        counts = skill['counts']
        skill.update(label=LABELS[skill['state']], total=counts.total(), **counts)
    this_week = week(today - timedelta(days=6), now)
    last_week = week(today - timedelta(days=13), before)
    change = None
    if this_week['total'] and last_week['total']:
        # 用原始次数比较，避免两个已经四舍五入的百分数再相减产生偏差。
        change = round(100 * (now['solo'] / this_week['total'] - before['solo'] / last_week['total']), 1)
    return {
        'current': this_week, 'previous': last_week, 'change': change, 'magnitude': abs(change or 0),
        'skills': sorted(skills.values(), key=lambda item: OUTCOMES.index(item['state'])),
        'error_groups': [{'state': key, 'label': LABELS[key], 'items': errors[key]} for key in OUTCOMES],
        'error_count': sum(map(len, errors.values())), 'independent': len(errors['solo']),
    }, latest


def family_progress(browsed, latest, links, families):
    viewed = {ref for root, ref in browsed if root in ('family', 'lab')}
    topics = defaultdict(list)
    counts = Counter()
    for tree in load_pedigrees()['trees']:
        key = tree['id']
        exercises = families[key]
        done = sum(qid in latest for qid in exercises)
        solo = sum(latest.get(qid) == 'solo' for qid in exercises)
        state = 'practised' if done else 'seen' if key in viewed else 'new'
        counts[state] += 1
        targets = sorted(exercises, key=lambda qid: (None, *OUTCOMES).index(latest.get(qid)))
        topics[tree['topic']].append({
            'name': key, 'state': state, 'done': done, 'solo': solo, 'total': len(exercises),
            'lesson': tree_url('family', branch='family-' + key), 'next': links[targets[0]],
        })
    groups = [{'title': title, 'items': items, 'done': sum(bool(item['done']) for item in items)}
              for title, items in topics.items()]
    return {'topics': groups, 'total': counts.total(), 'practised': counts['practised'],
            'seen': counts['seen'], 'new': counts['new']}


def recommendations(latest, links, transfers, families, usage):
    """先给有记录支持的建议。同一知识点只选一题，给新家谱留一个位置。"""
    result, included = [], set()

    def add(link, reason, title):
        key = link['skill']
        if key not in included:
            result.append({'link': link, 'reason': reason, 'title': title})
            included.add(key)

    if usage:
        item = usage[0]
        add(item['link'], item['reason'] + '。', '从拼写到运用')
    for status, reason in [('miss', '上次答错了，先看看讲解再做一次。'), ('help', '上次用过提示，这次试着自己完成。')]:
        for qid, outcome in latest.items():
            if outcome == status and len(result) < 2:
                link = links[qid]
                add(link, reason, SKILLS[link['skill']][0])
    for qid, outcome in latest.items():
        if outcome != 'solo' or len(result) >= 3:
            continue
        for other in transfers.get(qid, []):
            if other not in latest:
                add(links[other], f'你已独立答对 {links[qid]["word"]}，换个词试试同一条规律。', '举一反三')
    if len(result) < 3:
        rows = [row for topic in families['topics'] for row in topic['items']]
        for state, reason in [('seen', '看过这棵家谱了，做一道题试试。'), ('new', '从一个新词出发，看看它的家谱。'),
                              ('practised', '再看看同一家谱中的另一种用法。')]:
            choice = next((row for row in rows if row['state'] == state and row['next']['id'] not in latest), None)
            if choice:
                result.append({'link': {**choice['next'], 'lesson': choice['lesson']}, 'reason': reason,
                               'title': choice['name'] + ' 家谱'})
                break
    return result


def calendar_context(day, today, attempts, visits, links):
    first = day.replace(day=1)
    following = (first + timedelta(days=32)).replace(day=1)
    month = {'day__gte': first, 'day__lt': following}
    counts = {row['day']: row['n'] for row in attempts.filter(**month).values('day').annotate(n=Count('pk'))}
    catalog = visit_catalog()
    browsed, lessons = Counter(), []
    for when, root, reference in visits.filter(**month).order_by('pk').values_list('day', 'root', 'reference'):
        item = catalog.get((root, reference))
        if item:
            browsed[when] += 1
            if when == day:
                lessons.append(item)
    days = []
    for d in Calendar().itermonthdates(day.year, day.month):
        days.append({'date': d, 'views': browsed[d], 'total': counts.get(d, 0),
                     'active': d.month == day.month, 'future': d > today})
    details = []
    for row in attempts.filter(day=day).values('question_id').annotate(
        last=Max('pk'), aided=Count('pk', filter=Q(hint_source='speech')),
        **{key: Count('pk', filter=Q(outcome=key)) for key in OUTCOMES}
    ).order_by('-last'):
        details.append({**links[row['question_id']], **row})
    return {
        'day': day, 'today': today, 'days': days, 'weekdays': '一二三四五六日',
        'prev_month': first - timedelta(days=1) if first > date(1900, 1, 1) else None,
        'next_month': following if following <= today else None,
        'exercises': details, 'lessons': lessons, 'day_count': counts.get(day, 0),
        'day_solo': sum(item['solo'] for item in details),
        'day_aided': sum(item['aided'] for item in details),
    }


def personal_questions(user, plan='personal'):
    today = timezone.localdate()
    links = question_index()[0]
    report = word_report(attempt_totals(user, today, links), today, links)
    return [item['link']['id'] for item in report['retest' if plan == 'retest' else 'plan']]


@never_cache
@login_required
@require_GET
def growth_page(request):
    today = timezone.localdate()
    day = selected_day(request.GET.get('day', ''), today)
    links, families, transfers = question_index()
    attempts = TreeReviewAttempt.objects.filter(user=request.user, day__lte=today)
    visits = TreeStudyVisit.objects.filter(user=request.user, day__lte=today)
    rows = attempt_totals(request.user, today, links)
    browsed = set(visits.values_list('root', 'reference').distinct())
    overview, latest = progress_overview(rows, today, links)
    progress = family_progress(browsed, latest, links, families)
    report = word_report(rows, today, links)
    return render(request, 'words/tree_growth.html', {
        **overview, **calendar_context(day, today, attempts.filter(question_id__in=links), visits, links),
        'families': progress,
        'mastery': report, 'word_map': mastery_map(request.GET, report, browsed),
        'first_usage': first_usage_stats(rows, links, attempts),
        'suggestions': recommendations(latest, links, transfers, progress, report['usage']), 'tried': len(latest),
    })
