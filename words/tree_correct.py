"""根据家谱和构词实验室的搭配编排改错题，错拼只用于屏幕对照。"""
import json
import re

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from . import pedigrees, tree_lab, tree_lab_demos
from .tree_practice import chinese, lesson, lookup, options, require, sentence_question
from .tree_skills import SKILLS

SOURCE = settings.BASE_DIR / 'content_sources' / 'word-correct.json'
FIELDS = {'word', 'typo', 'parts', 'skill', 'sentence', 'prompt', 'hint', 'reasons'}


def error_positions(typo, word, parts):
    """遗漏的字母点空缺两侧均可。连续相同的字母多写一个时，两处都算。"""
    before, _ = tree_lab_demos.compare(parts, typo, word, 'spelling')
    marks = {i for i, tile in enumerate(before) if tile['mode'] != 'keep'}
    offset = 0
    for part in parts:
        if isinstance(part, str):
            offset += len(part)
            continue
        old, new = part
        if not old:
            marks.update(i for i in (offset - 1, offset) if 0 <= i < len(typo))
        elif not new and len(old) == 1:
            for i in (offset - 1, offset + 1):
                if 0 <= i < len(typo) and typo[i] == old:
                    marks.add(i)
        offset += len(old)
    require(0 < len(marks) < len(typo), f'请明确标出局部改动：{word}')
    return sorted(marks)


def build_correct_questions(data):
    require(isinstance(data, dict) and set(data) == {'schema_version', 'questions'}
            and data['schema_version'] == 1 and isinstance(data['questions'], list)
            and data['questions'], '改错题版本或题目列表')
    trees = pedigrees.load_data()['trees']
    families = {node['en']: (tree['id'], node) for tree in trees for node in tree['nodes']}
    sentences = {node['example']['en'].casefold() for tree in trees for node in tree['nodes']}
    labs = tree_lab.load_data()[0]
    seen, typos, questions = set(), set(), []
    for row in data['questions']:
        require(isinstance(row, dict) and set(row) in (FIELDS, FIELDS | {'spelling'}), '改错题字段')
        word, typo = row['word'], row['typo']
        base, node = lookup(families, word, '改错题原课')
        require(tree_lab.letters(typo) and typo not in families and typo not in typos and word not in seen,
                f'改错题重复或错拼与家谱词冲突：{word}')
        seen.add(word)
        typos.add(typo)
        marks = error_positions(typo, word, row['parts'])
        reasons = options(row, 'reasons', 3)
        require(all(chinese(item) and word not in item.casefold() for item in [*reasons, row['hint']]),
                f'改错题提示或原因缺失或直接给出答案：{word}')
        lookup(SKILLS, row['skill'], '改错题复习重点')
        # 常见误搭直接沿用实验室纠正理由；额外的拼写错误仍需能回到实验室的正确变化。
        lab = labs[base]
        route = next((route for route, steps in lab['paths'].items() if steps[-1][1]['en'] == word), None)
        require(route is not None, f'找不到改错题的实验室路径：{word}')
        correction = next((item for (prefix, suffix), item in lab['errors'].items()
                           if prefix + base + suffix == typo), None)
        if correction:
            replacement, explanation = correction
            require(replacement == route and 'spelling' not in row, f'实验室纠正目标不符或说明重复：{word}')
        else:
            explanation = row.get('spelling')
            require(chinese(explanation) and word in explanation, f'额外错拼缺少正确拼写说明：{word}')
        # 让公共语境校验核对唯一目标词；界面由学习者自行改写，不提供拼写选项。
        q = sentence_question('correct', row, [word], explanation,
                              lesson('family', branch='family-' + base, word=word), ipa=node['ipa'])
        require(not re.search(rf'\b{typo}\b', q['speech'], re.I), f'朗读句中含错拼：{word}')
        require(q['speech'].casefold() not in sentences, f'改错题语境重复：{word}')
        sentences.add(q['speech'].casefold())
        q.update(choices=[], typo=typo, marks=marks, reasons=reasons, parts=row['parts'], skill=row['skill'],
                 lab_url=tree_lab.lab_url(base, route))
        questions.append(q)
    return questions


def get_correct_questions():
    try:
        data = json.loads(SOURCE.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise ImproperlyConfigured(f'无法读取改错练习文件 {SOURCE.name}') from exc
    return build_correct_questions(data)
