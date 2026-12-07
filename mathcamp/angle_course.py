"""三角形内角和。先验算题设、图形标记与等式，再将同一份资料交给讲解和训练。"""

from fractions import Fraction
from functools import lru_cache
import json
from pathlib import Path
from random import choice, shuffle

from django.http import Http404
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .angle_figures import construct, geometry, measure, pieces_model
from .arithmetic import value
from .content import ID, require, text


DATA = Path(__file__).parent / 'data' / 'triangle-angles.json'


def prepare_problem(item):
    for field in ('title', 'prompt', 'hint'):
        text(item[field])
    fig = item['figure']
    points, _ = construct(fig)
    n = fig.get('sides', {'quad': 4, 'parallelogram': 4, 'pentagon': 5}.get(fig['kind'], 3))
    target = item['target']
    angle = target if len(target) == 3 and target.isupper() else None
    require(not angle or angle not in fig.get('given', []), '待求角不能标成已知角')
    choices = item.get('choices')
    if target == 'choice':
        require(
            isinstance(choices, list)
            and len(choices) >= 2
            and len(set(choices)) == len(choices)
            and item['answer'] in choices,
            '选项与答案不匹配',
        )
        for option in choices:
            text(option)
        correct = choices.index(item['answer'])
        answer = item['answer']
    elif angle:
        answer = correct = round(measure(points, angle))
    elif target == 'difference':
        first, second = item['compare']
        delta = measure(points, first) - measure(points, second)
        require(delta >= 0 and abs(delta - round(delta)) < 1e-6, '角差无效')
        answer = correct = round(delta)
    else:
        totals = {'sum': (n - 2) * 180, 'pieces': n - 2, 'diagonals': n - 3, 'sides': n}
        require(target in totals and (target == 'sum' or fig['kind'] == 'fan'), '未知的训练目标')
        answer = correct = totals[target]
    steps = item['steps']
    require(isinstance(steps, list) and len(steps) >= 2, '讲解至少要有两步')
    for step in steps:
        text(step['why'])
        equation = step.get('equation')
        if equation:
            text(equation)
            expressions = equation.replace('°', '').split('=')
            require(
                len(expressions) >= 2 and len({value(expr) for expr in expressions}) == 1,
                f'等式不成立 {equation}',
            )
        if 'focus' in step:
            require(
                isinstance(step['focus'], list)
                and all(
                    isinstance(key, str) and 1 <= len(key) <= 3 and set(key) <= points.keys()
                    for key in step['focus']
                ),
                '图上定位点不正确',
            )
        if 'reveal' in step:
            known = measure(points, step['reveal'])
            require(equation and abs(known - float(value(expressions[-1]))) < 1e-6, '中间角度与本步计算不符')
    if target != 'choice':
        final = steps[-1].get('equation', '').replace('°', '').split('=')[-1]
        require(final and value(final) == Fraction(answer), f'{item["id"]} 最后一步须与题图答案一致')
    reveals = [step.get('reveal') for step in steps]
    if angle:
        require(angle in reveals, '待求角应在讲解中揭示')
    return {**item, 'diagram': geometry(fig, angle, reveals), 'correct': correct, 'result': answer}


def validate(source):
    lessons = source['lessons']
    require(isinstance(lessons, list) and lessons, '缺少专题课程')
    ids = set()
    for lesson in lessons:
        require(
            ID.fullmatch(lesson['id']) and lesson['id'] not in ids and lesson['id'] != 'practice',
            '课程 ID 无效',
        )
        ids.add(lesson['id'])
        for field in ('title', 'question', 'goal', 'activity'):
            text(lesson[field])
        for field in ('examples', 'exercises'):
            require(isinstance(lesson[field], list) and lesson[field], '缺少例题或练习')
            for item in lesson[field]:
                require(ID.fullmatch(item['id']) and item['id'] not in ids, '题目 ID 无效或重复')
                ids.add(item['id'])
            lesson[field] = [dict(prepare_problem(item), lesson_id=lesson['id']) for item in lesson[field]]
    return lessons


@lru_cache(maxsize=1)
def course():
    return validate(json.loads(DATA.read_text(encoding='utf8')))


def context(slug=None):
    lessons = course()
    ctx = {'lessons': lessons, 'study_area': 'math'}
    if slug:
        for i, lesson in enumerate(lessons):
            if lesson['id'] == slug:
                ctx.update(
                    lesson=lesson, number=i + 1, next_lesson=lessons[i + 1] if i + 1 < len(lessons) else None
                )
                break
        else:
            raise Http404('没有找到这一课')
    return ctx


@require_safe
def overview(request):
    ctx = context()
    ctx['preview'] = pieces_model(56, 62)
    return render(request, 'mathcamp/angles/index.html', ctx)


@require_safe
def lesson_page(request, slug):
    ctx = context(slug)
    if slug == 'straight-angle':
        ctx['models'] = [
            (label, pieces_model(a, b))
            for label, a, b in [('锐角三角形', 50, 60), ('直角三角形', 35, 55), ('钝角三角形', 108, 32)]
        ]
    return render(request, 'mathcamp/angles/lesson.html', ctx)


@never_cache
@require_safe
def practice(request, slug=None):
    ctx = context(slug)
    if slug:
        problems = ctx['lesson']['exercises']
    else:
        problems = [choice(lesson['exercises']) for lesson in ctx['lessons']]
        shuffle(problems)
    return render(request, 'mathcamp/angles/practice.html', {**ctx, 'items': problems})
