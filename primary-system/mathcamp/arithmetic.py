"""简便运算的文件课程。逐行核对等式后，讲解和练习共用同一份解法。"""
import ast
from fractions import Fraction
from functools import lru_cache
import json
import operator
from pathlib import Path
import re
from random import choice, shuffle

from django.http import Http404
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .content import ID, require, text


DATA_PATH = Path(__file__).parent / 'data' / 'arithmetic.json'
TRANS = str.maketrans({'×': '*', '÷': '/', '−': '-', '（': '(', '）': ')', ' ': ''})
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def series_value(expression):
    """Check both written ends against the same equally spaced sequence."""
    require(re.fullmatch(r'\d+(?:[+-]\d+)+[+-]…(?:[+-]\d+)+', expression), '数列省略号用法不正确')
    left, right = expression.split('…')
    first = [int(n) for n in re.findall(r'[+-]?\d+', left)]
    last = [int(n) for n in re.findall(r'[+-]\d+', right)]
    step = abs(first[1]) - first[0]
    require(step and 0 < first[0] <= 10000 and 0 < abs(last[-1]) <= 10000, '数列范围不正确')
    terms = list(range(first[0], abs(last[-1]) + (1 if step > 0 else -1), step))
    if first[1] < 0:
        terms = [n if i % 2 == 0 else -n for i, n in enumerate(terms)]
    require(len(terms) > len(first) + len(last) and terms[:len(first)] == first and
            terms[-len(last):] == last and (left[-1] == '+') == (terms[len(first)] > 0), '数列首尾或符号不一致')
    return sum(terms)


def value(line):
    source = line.translate(TRANS)
    if '…' in source:
        return series_value(source)
    require(re.fullmatch(r'[0-9.+*/()-]+', source) and len(source) <= 200, '算式含未支持的字符')

    def solve(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return Fraction(ast.get_source_segment(source, node))
        require(isinstance(node, ast.BinOp) and type(node.op) in OPS, '算式只支持四则运算')
        return OPS[type(node.op)](solve(node.left), solve(node.right))

    return solve(ast.parse(source, mode='eval').body)


def checked_steps(item):
    steps = item['steps']
    require(isinstance(steps, list) and len(steps) >= 3, '解法需包含原式、变形与结果')
    for line in steps:
        text(line)
    require(re.fullmatch(r'\d+(?:\.\d+)?', steps[-1]), '最后一步应为数值')
    answer = Fraction(steps[-1])
    require(all(value(line) == answer for line in steps[:-1]), f'变形不等值：{steps}')
    return answer


def prepare_demo(method):
    """Build the plain equation and its highlighted pieces from the same frame."""
    if 'visual' not in method:
        return method
    visual = method['visual']
    require(isinstance(visual, dict), '演示配置应是对象')
    groups = visual.get('groups')
    require(isinstance(groups, list) and 1 <= len(groups) <= 3, '演示需要一至三组图例')
    for label in groups:
        text(label)
    frames = []
    lines = []
    seen = set()
    require(isinstance(visual.get('frames'), list) and len(visual['frames']) >= 3, '演示至少需要三步')
    for frame in visual['frames']:
        require(isinstance(frame, dict), '演示步骤应是对象')
        text(frame.get('caption'))
        require(isinstance(frame.get('parts'), list) and frame['parts'], '演示缺少算式')
        pieces = []
        for part in frame['parts']:
            if isinstance(part, str):
                pieces.append({'text': part})
            else:
                require(isinstance(part, list) and len(part) == 2, '色块需要组号和文字')
                group, term = part
                require(type(group) is int and 1 <= group <= len(groups), '色块没有对应图例')
                text(term)
                seen.add(group)
                pieces.append({'text': term, 'group': group})
        lines.append(''.join(piece['text'] for piece in pieces))
        frames.append({'pieces': pieces, 'caption': frame['caption']})
    require(seen == set(range(1, len(groups) + 1)), '图例与色块不对应')
    return {**method, 'steps': lines, 'frames': frames, 'hint': frames[0]['caption']}


def validate_lessons(lessons):
    require(isinstance(lessons, list) and lessons, '缺少简便运算课程')
    lesson_ids = set()
    for lesson in lessons:
        slug = lesson['id']
        require(ID.fullmatch(slug) and slug not in lesson_ids and slug != 'practice', '课程 ID 无效')
        lesson_ids.add(slug)
        for key in ('title', 'lead', 'group'):
            text(lesson[key])
        require(lesson['methods'], '课程需要方法')
        ids = set()
        lesson['methods'] = [prepare_demo(method) for method in lesson['methods']]
        for method in lesson['methods']:
            require(ID.fullmatch(method['id']) and method['id'] not in ids, '方法 ID 无效')
            ids.add(method['id'])
            for key in ('title', 'rule', 'hint'):
                text(method[key])
            checked_steps(method)
            if 'pair_target' in method:
                parts = method['steps'][0].split(' + ')
                require(len(parts) == 4 and all(p.isdecimal() for p in parts), '配对图需要四个加数')
                start, *others = map(int, parts)
                target = method['pair_target']
                require(type(target) is int and target % 100 == 0 and
                        sum(start + n == target for n in others) == 1 and
                        (start + sum(others) - target) % 100 == 0, '配对图需要两对整百的伙伴')
            if 'rectangle' in method:
                height, left, right = method['rectangle']
                require(all(type(n) is int and n > 0 for n in (height, left, right)) and
                        method['steps'][0] == f'{height} × （{left} + {right}）', '面积图应与原式对应')
            require(method['exercises'], '方法需要配套练习')
            for item in method['exercises']:
                require(ID.fullmatch(item['id']) and item['id'] not in ids, '练习 ID 无效')
                ids.add(item['id'])
                text(item['hint'])
                answer = checked_steps(item)
                if 'prompt' in item:
                    text(item['prompt'])
                if 'blank' in item:
                    text(item['blank'])
                    require(item['blank'].count('□') == 1 and item['blank'].count('=') == 1, '填空题应有一处空格和一个等号')
                    sides = item['blank'].replace('□', item['steps'][-1]).split('=')
                    require(value(sides[0]) == value(sides[1]), '填空答案与题干不符')
                if 'choices' in item:
                    options = item['choices']
                    require(isinstance(options, list) and len(options) >= 2 and 'blank' not in item, '选式题结构不完整')
                    require(sum(value(option) == answer for option in options) == 1, '选式题需要唯一正确的等值算式')
    return lessons


@lru_cache(maxsize=1)
def lessons():
    return validate_lessons(json.loads(DATA_PATH.read_text(encoding='utf-8')))


def questions(lesson):
    for method in lesson['methods']:
        for item in method['exercises']:
            yield dict(item, method=method, lesson=lesson)


def context(slug=None):
    course = lessons()
    ctx = {'lessons': course, 'study_area': 'math'}
    if slug is not None:
        current = next((lesson for lesson in course if lesson['id'] == slug), None)
        if current is None:
            raise Http404('没有找到这一课。')
        ctx['lesson'] = current
    return ctx


@require_safe
def overview(request):
    ctx = context()
    ctx['groups'] = {}
    for lesson in ctx['lessons']:
        ctx['groups'].setdefault(lesson['group'], []).append({
            **lesson, 'count': sum(len(method['exercises']) for method in lesson['methods']),
        })
    ctx['featured'] = next(method for lesson in ctx['lessons'] for method in lesson['methods'] if 'rectangle' in method)
    return render(request, 'mathcamp/arithmetic/index.html', ctx)


@require_safe
def lesson_page(request, slug):
    ctx = context(slug)
    ctx['methods'] = [dict(method, addends=method['steps'][0].split(' + ')) if 'pair_target' in method else method
                      for method in ctx['lesson']['methods']]
    return render(request, 'mathcamp/arithmetic/lesson.html', ctx)


@never_cache
@require_safe
def practice(request, slug=None):
    ctx = context(slug)
    if slug:
        items = list(questions(ctx['lesson']))
    else:
        items = [choice(list(questions(lesson))) for lesson in ctx['lessons']]
        shuffle(items)
    for item in items:
        if 'choices' in item:
            answer = Fraction(item['steps'][-1])
            item['correct'] = next(i for i, opt in enumerate(item['choices']) if value(opt) == answer)
            item['solution_choice'] = item['choices'][item['correct']]
        else:
            item['correct'] = item['steps'][-1]
    return render(request, 'mathcamp/arithmetic/practice.html', {**ctx, 'items': items})
